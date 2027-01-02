"""Streamlit front end for the CareerOS FastAPI service.

Run the API first, then: streamlit run src/careeros/streamlit_app.py
"""
from __future__ import annotations

import os
import uuid
from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo
from urllib.parse import quote_plus

import httpx
import streamlit as st

API_URL = os.getenv("CAREEROS_API_URL", "http://127.0.0.1:8000").rstrip("/")
API_TOKEN = os.getenv("CAREEROS_API_TOKEN", "")
USER_TIMEZONE = ZoneInfo(os.getenv("CAREEROS_TIMEZONE", "America/New_York"))

STATUS_LABELS = {
    "saved": "Saved",
    "applied": "Applied",
    "applied_no_response": "Applied — waiting for response",
    "hr_call": "HR call",
    "screening": "Recruiter / HR screening",
    "interview": "Interview",
    "technical_interview": "Technical interview",
    "final_interview": "Final interview",
    "offer": "Offer",
    "rejected": "Rejected",
    "withdrawn": "Withdrawn",
}
RESEARCH_CATEGORIES = {
    "role_requirements": "Official role requirements",
    "company_context": "Company and team",
    "employee_feedback": "Employee and candidate feedback",
    "similar_profiles": "People in similar roles",
    "eligibility": "Location, travel, and eligibility",
}


def api(path: str, method: str = "GET", payload: dict | None = None):
    headers = {"X-CareerOS-Token": API_TOKEN} if API_TOKEN else {}
    try:
        response = httpx.request(
            method, f"{API_URL}{path}", json=payload, headers=headers, timeout=30.0
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        detail = getattr(getattr(exc, "response", None), "text", "") or str(exc)
        st.error(f"CareerOS API request failed: {detail}")
        return None
    return response.json() if response.content else {}


def search_url(query: str) -> str:
    return "https://www.google.com/search?q=" + quote_plus(query)


def role_research_links(company: str, role: str) -> dict[str, str]:
    subject = f'"{company}" "{role}"'
    return {
        "Reddit": search_url(f"site:reddit.com {subject} interview OR work OR hiring"),
        "Indeed": search_url(f"site:indeed.com/cmp {company} reviews"),
        "Glassdoor": search_url(f"site:glassdoor.com {company} reviews interview {role}"),
        "Blind / Fishbowl": search_url(
            f"(site:teamblind.com OR site:fishbowlapp.com) {subject} interview OR role"
        ),
        "Similar public profiles": search_url(
            f"site:linkedin.com/in {subject} engineer OR scientist"
        ),
        "Official company sources": search_url(
            f"{company} {role} team engineering blog case study"
        ),
    }


def parse_gates(raw: str) -> list[dict]:
    gates = []
    for line in raw.splitlines():
        if not line.strip():
            continue
        parts = [part.strip() for part in line.split("|", 2)]
        if len(parts) < 2:
            raise ValueError(
                "Use one required item per line: requirement | met/partly_met/not_met/unknown | evidence note"
            )
        status = parts[1].casefold()
        if status not in {"met", "partly_met", "not_met", "unknown"}:
            raise ValueError(f"Unknown gate status on line: {line}")
        gates.append(
            {
                "requirement": parts[0],
                "status": status,
                "evidence_note": parts[2] if len(parts) == 3 else "",
            }
        )
    return gates


def show_candidacy():
    st.header("Candidacy review")
    st.caption(
        "Use the current employer posting, public feedback, and comparable public profiles. "
        "CareerOS records your sources and checks your evidence; it does not scrape sites."
    )
    with st.form("candidacy"):
        left, right = st.columns(2)
        title = left.text_input("Role title")
        company = right.text_input("Company")
        location = st.text_input("Location")
        job_url = st.text_input("Company career site or posting URL")
        market = st.selectbox("Target job market", ["global", "north_america", "uk_ireland", "europe", "india", "australia_nz", "singapore", "other"], format_func=lambda value: {"global":"Global","north_america":"United States and Canada","uk_ireland":"United Kingdom and Ireland","europe":"Europe","india":"India","australia_nz":"Australia and New Zealand","singapore":"Singapore","other":"Other market"}[value])
        posting_source = st.selectbox("Posting source", ["company_career_site", "manual"], format_func=lambda value: "Company career site" if value == "company_career_site" else "Other source")
        description = st.text_area("Full job description", height=220)
        gates_text = st.text_area(
            "Required qualifications and practical gates",
            placeholder=(
                "CFD or FEA experience | met | Shown in AIRFAANS and Rolls-Royce work\n"
                "Three years after master's | unknown | Confirm exact posting wording"
            ),
            help="One item per line: requirement | met, partly_met, not_met, or unknown | evidence note.",
        )
        submitted = st.form_submit_button("Assess candidacy", type="primary")

    if company and title:
        market_result = api(f"/api/job-sources?market={quote_plus(market)}&title={quote_plus(title)}&location={quote_plus(location)}&company={quote_plus(company)}")
        if market_result and market_result.get("sources"):
            st.subheader("Job sources for " + market_result.get("market_label", market))
            source_columns = st.columns(3)
            for index, source in enumerate(market_result["sources"]):
                with source_columns[index % 3]:
                    st.link_button(source["name"], source["url"], use_container_width=True)
            st.caption("These open public search results. Review the employer posting yourself and paste its URL and description into CareerOS. Arbitrary career pages are not fetched automatically.")
        st.subheader("Research the role")
        cols = st.columns(3)
        for index, (label, url) in enumerate(role_research_links(company, title).items()):
            with cols[index % 3]:
                st.link_button(label, url, use_container_width=True)
        st.info(
            "Review and save source-linked notes in the Research tab. Search results and "
            "review-site posts are incomplete and may not represent the hiring team."
        )

    if submitted:
        try:
            gates = parse_gates(gates_text)
        except ValueError as exc:
            st.error(str(exc))
            return
        if len(description.strip()) < 20:
            st.error("Paste the full current job description.")
            return
        result = api(
            "/api/candidacy/review",
            "POST",
            {
                "job": {
                    "title": title,
                    "company": company,
                    "location": location,
                    "url": job_url,
                    "description": description,
                    "source": posting_source,
                },
                "hard_gates": gates,
            },
        )
        if not result:
            return
        st.session_state["last_candidacy_review"] = result
        st.session_state["last_candidacy_key"] = (company, title, job_url)

    result = st.session_state.get("last_candidacy_review")
    current_key = (company, title, job_url)
    if result and st.session_state.get("last_candidacy_key") == current_key:
        st.subheader("Assessment")
        decisions = {
            "apply": "Apply",
            "apply_as_stretch": "Apply as a stretch",
            "do_not_prioritize": "Do not prioritize",
            "review_incomplete": "Review incomplete",
        }
        st.warning(f"**{decisions.get(result['decision'], result['decision'])}.** {result['reason']}")
        analysis = result["analysis"]
        st.metric("First-pass evidence match", f"{analysis['fit_score']} / 100")
        st.caption(analysis.get("score_limitations", "Text overlap is a first-pass aid. Review the full posting and supporting records."))
        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("**Evidence that matches**")
            if analysis["evidence"]:
                for item in analysis["evidence"]:
                    st.write(
                        f"- {item['statement']} "
                        f"({'verified' if item['verified'] else 'needs candidate review'})"
                    )
                    match=next((row for row in analysis.get("evidence_matches",[]) if row["achievement_id"]==item["id"]),None)
                    if match:
                        st.caption("Text overlap: " + (", ".join(match["matching_terms"]) or "No shared keywords shown") + " · " + match["review_note"])
                    source_detail=next((row for row in result.get("evidence_sources",[]) if row["achievement_id"]==item["id"]),None)
                    if source_detail and source_detail["sources"]:
                        for source in source_detail["sources"]:
                            st.caption(f"Source: {source['title']} · {source['kind']} · recorded {source.get('recorded_at', 'date not recorded')} · reviewed {source.get('reviewed_at') or 'not reviewed'} · {source.get('url') or 'no URL recorded'}")
                    else:
                        st.caption("No source record is linked to this achievement yet.")
            else:
                st.write("No matching achievements are recorded.")
        with col_b:
            st.markdown("**Requirements to examine**")
            for gap in analysis["gaps"]:
                st.write(f"- {gap}")
            if not analysis["gaps"]:
                st.write("No text-matching gaps were found; this does not prove every requirement is met.")
        st.markdown("**Research coverage**")
        for category, details in result["research_coverage"].items():
            label = RESEARCH_CATEGORIES.get(category, category)
            stale=details.get("stale_sources",0); undated=details.get("undated_sources",0); future=details.get("future_dated_sources",0)
            mark = "Current source recorded" if details["complete"] else (f"Needs refresh ({stale} stale, {undated} undated, {future} future dated)" if details["sources"] else "Missing")
            st.write(f"- {label}: {mark}")
            for source in details["sources"]:
                st.caption(f"{source['topic']} · checked {source.get('checked_at') or 'date missing'} · {source['url']}")
                st.write(source["findings"])
        if result["hard_gates"]:
            st.markdown("**Required gates**")
            for gate in result["hard_gates"]:
                st.write(f"- {gate['requirement']}: {gate['status']} — {gate['evidence_note']}")
        st.caption(result["caveat"])


def show_research():
    st.header("Source notes")
    with st.form("research_note"):
        company = st.text_input("Company")
        role = st.text_input("Role title (optional)")
        category = st.selectbox(
            "Research category",
            list(RESEARCH_CATEGORIES),
            format_func=lambda value: RESEARCH_CATEGORIES[value],
        )
        topic = st.text_input("Topic")
        source_url = st.text_input("Source URL")
        checked_at = st.date_input("Date checked", value=date.today())
        findings = st.text_area(
            "What the source says and what you infer",
            height=140,
            help="Separate direct facts from your interpretation. Include limitations or sample size.",
        )
        save = st.form_submit_button("Save source note")
    if save:
        result = api(
            "/api/research",
            "POST",
            {
                "id": str(uuid.uuid4()),
                "company": company,
                "role": role,
                "category": category,
                "topic": topic,
                "source_url": source_url,
                "source_kind": "candidate_reviewed_public_source",
                "checked_at": checked_at.isoformat(),
                "findings": findings,
            },
        )
        if result:
            st.success("Source note saved.")
    notes = api("/api/research") or []
    if notes:
        for note in reversed(notes):
            with st.expander(
                f"{note['company']} · {RESEARCH_CATEGORIES.get(note.get('category'), note.get('category'))} · {note['topic']}"
            ):
                st.write(note["findings"])
                st.link_button("Open source", note["source_url"])
                st.caption(f"Role: {note.get('role') or 'General company context'} · Checked: {note.get('checked_at') or 'date not recorded'}")
    else:
        st.info("No source notes saved yet.")


def show_application_tools():
    st.header("Resume comparison and interview practice")
    st.caption("Use the current job posting. Results are drafts based on saved candidate records.")
    with st.form("application_tools"):
        title=st.text_input("Role title",key="tools_title")
        company=st.text_input("Company",key="tools_company")
        job_url=st.text_input("Company career site or posting URL",key="tools_url")
        posting_source=st.selectbox("Posting source",["company_career_site","manual"],format_func=lambda value:"Company career site" if value=="company_career_site" else "Other source",key="tools_source")
        description=st.text_area("Full job description",height=180,key="tools_description")
        action=st.radio("Prepare",["Compare tailored resume with saved profile","Build interview practice prompts"],horizontal=True)
        submitted=st.form_submit_button("Prepare review",type="primary")
    if submitted:
        if len(description.strip())<20:
            st.error("Paste the current job description first.")
            return
        payload={"title":title,"company":company,"description":description,"url":job_url,"source":posting_source}
        endpoint="/api/resume/compare" if action.startswith("Compare") else "/api/interview/prep"
        result=api(endpoint,"POST",payload)
        if result:
            st.session_state["application_tools_result"]=(action,result)
    saved=st.session_state.get("application_tools_result")
    if not saved:
        return
    action,result=saved
    if action.startswith("Compare"):
        st.subheader("What the tailored draft selects")
        st.write(f"**Headline:** {result['changes']['headline']['before']} → {result['changes']['headline']['after']}")
        st.write("**Skills included:** " + (", ".join(result["changes"]["skills_added"]) or "None selected"))
        st.write("**Profile skills left out:** " + (", ".join(result["changes"]["skills_not_selected"]) or "None"))
        left,right=st.columns(2)
        with left:
            st.markdown("**Selected achievements**")
            for item in result["changes"]["achievements_selected"]:
                st.write(f"- {item['statement']} ({'verified' if item['verified'] else 'needs review'})")
        with right:
            st.markdown("**Not selected for this role**")
            for item in result["changes"]["achievements_not_selected"]:
                st.write(f"- {item['statement']}")
        st.warning(result["notice"])
    else:
        st.subheader(f"Practice prompts · {result['job']['title']}")
        for prompt in result["prompts"]:
            with st.expander(prompt["question"]):
                if prompt["evidence"]:
                    st.caption(f"Linked achievement · {'verified' if prompt['verified'] else 'needs review'}")
                    st.write(prompt["evidence"])
                st.markdown("**Follow-up questions**")
                for question in prompt["follow_ups"]:
                    st.write(f"- {question}")
                st.info(prompt["answer"])
        st.caption(result["notice"])


def show_tracker():
    st.header("Application tracker")
    applications = api("/api/applications") or []
    jobs = {job["id"]: job for job in (api("/api/jobs") or [])}
    counts = {
        "Saved": sum(app["status"] == "saved" for app in applications),
        "Waiting": sum(app["status"] in {"applied", "applied_no_response"} for app in applications),
        "HR calls": sum(app["status"] in {"hr_call", "screening"} for app in applications),
        "Interviews": sum(
            app["status"] in {"interview", "technical_interview", "final_interview"}
            for app in applications
        ),
        "Offers": sum(app["status"] == "offer" for app in applications),
        "Rejected": sum(app["status"] == "rejected" for app in applications),
    }
    columns = st.columns(len(counts))
    for column, (label, count) in zip(columns, counts.items()):
        column.metric(label, count)

    if not applications:
        st.info("Save a role from Job Match to start tracking it.")
        return
    for app in sorted(applications, key=lambda item: item.get("updated_at", ""), reverse=True):
        job = jobs.get(app["job_id"], {})
        title = f"{job.get('title', 'Saved role')} — {job.get('company', 'Unknown company')}"
        with st.expander(f"{title} · {STATUS_LABELS.get(app['status'], app['status'])}"):
            if not job.get("is_open", True):
                st.caption("This posting is closed or expired. Your application history is kept.")
            with st.form(f"application-{app['id']}"):
                status = st.selectbox(
                    "Current stage",
                    list(STATUS_LABELS),
                    index=list(STATUS_LABELS).index(app["status"]),
                    format_func=lambda value: STATUS_LABELS[value],
                )
                notes = st.text_area("Notes, contacts, and next actions", value=app.get("notes", ""))
                has_followup = st.checkbox(
                    "Set a follow-up date",
                    value=bool(app.get("follow_up_date")),
                )
                followup = st.date_input(
                    "Next follow-up date",
                    value=date.fromisoformat(app["follow_up_date"]) if app.get("follow_up_date") else date.today(),
                    disabled=not has_followup,
                )
                add_interview = st.checkbox("Add an interview or HR event")
                event_stage = st.selectbox(
                    "Event type",
                    ["hr_call", "screening", "interview", "technical_interview", "final_interview"],
                    format_func=lambda value: STATUS_LABELS[value],
                )
                event_date = st.date_input("Event date", value=date.today(), key=f"event-date-{app['id']}")
                event_time = st.time_input("Event time", value=time(12, 0), key=f"event-time-{app['id']}")
                event_notes = st.text_input("Event notes", key=f"event-notes-{app['id']}")
                save = st.form_submit_button("Save application")
            if save:
                events = list(app.get("interview_events", []))
                if add_interview:
                    scheduled = datetime.combine(event_date, event_time).replace(tzinfo=USER_TIMEZONE)
                    events.append(
                        {
                            "id": str(uuid.uuid4()),
                            "stage": event_stage,
                            "scheduled_at": scheduled.isoformat(),
                            "notes": event_notes,
                        }
                    )
                result = api(
                    f"/api/applications/{app['id']}",
                    "PATCH",
                    {
                        "status": status,
                        "notes": notes,
                        "follow_up_date": followup.isoformat() if has_followup else None,
                        "interview_events": events,
                    },
                )
                if result:
                    st.success("Application saved.")
                    st.rerun()
            history = app.get("stage_history", [])
            if history:
                st.markdown("**Stage history**")
                for item in reversed(history):
                    st.write(
                        f"- {STATUS_LABELS.get(item['status'], item['status'])} · "
                        f"{item['changed_at'][:10]} {item.get('note', '')}"
                    )
            events = app.get("interview_events", [])
            if events:
                st.markdown("**Interview and HR dates**")
                for event in sorted(events, key=lambda item: item["scheduled_at"]):
                    st.write(
                        f"- {STATUS_LABELS.get(event['stage'], event['stage'])} · "
                        f"{event['scheduled_at'][:16].replace('T', ' ')} · {event.get('notes', '')}"
                    )


def main():
    st.set_page_config(page_title="CareerOS", page_icon="🧭", layout="wide")
    st.title("CareerOS")
    st.caption("Career decisions grounded in evidence, company research, and an honest view of gaps.")
    if API_TOKEN:
        st.caption("API access token loaded from CAREEROS_API_TOKEN.")
    tabs = st.tabs(["Candidacy review", "Applications", "Research", "Resume and interview"])
    with tabs[0]:
        show_candidacy()
    with tabs[1]:
        show_tracker()
    with tabs[2]:
        show_research()
    with tabs[3]:
        show_application_tools()


if __name__ == "__main__":
    main()
