from contextlib import asynccontextmanager
from datetime import date, datetime, timezone
from pathlib import Path
from io import BytesIO
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi import Request
import hmac, os, re
from .evaluation import evaluate, evaluate_by_role_family
from .matching import rank_achievements, score_achievements
from .discovery import refresh, scheduled_refresh
from apscheduler.schedulers.background import BackgroundScheduler
from zoneinfo import ZoneInfo
from datetime import timedelta
from fastapi.responses import HTMLResponse
import httpx
import zipfile
from .models import *
from .store import Store, uid
from .services import job_analysis, save_job, tailor, resume_comparison, interview_prep, outreach_draft, outreach_metrics, resume_pdf, resume_docx, extract_resume_text
from .orchestrator import run_application_workflow
from .collectors import ashby, greenhouse, lever, github_readme
from .market_sources import market_options, search_links

store=Store()
scheduler=BackgroundScheduler()
@asynccontextmanager
async def lifespan(app):
    store.init()
    store.expire_unapplied_jobs()
    scheduler.add_job(
        store.expire_unapplied_jobs,
        "interval",
        hours=1,
        id="expire-unapplied-jobs",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    boards = any(
        os.getenv(name, "").strip()
        for name in (
            "CAREEROS_GREENHOUSE_BOARDS",
            "CAREEROS_LEVER_BOARDS",
            "CAREEROS_ASHBY_BOARDS",
        )
    )
    if boards:
        hour=max(0,min(23,int(os.getenv("CAREEROS_DAILY_HOUR","7"))))
        minute=max(0,min(59,int(os.getenv("CAREEROS_DAILY_MINUTE","0"))))
        timezone_name=os.getenv("CAREEROS_TIMEZONE","America/New_York")
        scheduler.add_job(lambda: scheduled_refresh(store),"cron",hour=hour,minute=minute,timezone=ZoneInfo(timezone_name),id="daily-job-discovery",replace_existing=True)
    if not scheduler.running:
        scheduler.start()
    try: yield
    finally:
        if scheduler.running: scheduler.shutdown(wait=False)
app=FastAPI(title="CareerOS",description="Evidence-backed career intelligence, job matching and application tracking.",version="0.1.0",lifespan=lifespan)

class RequestSizeLimitMiddleware:
    """Bound request bodies before FastAPI parses JSON or multipart uploads."""
    def __init__(self, app):
        self.app=app
        self.default_limit=1*1024*1024
        self.resume_limit=8*1024*1024+64*1024
    async def __call__(self, scope, receive, send):
        if scope["type"]!="http":
            await self.app(scope,receive,send)
            return
        limit=self.resume_limit if scope.get("path")=="/api/profile/resume" else self.default_limit
        headers=dict(scope.get("headers",[]))
        content_length=headers.get(b"content-length")
        if content_length:
            try: declared=int(content_length)
            except ValueError:
                await JSONResponse({"detail":"Invalid Content-Length header."},status_code=400)(scope,receive,send)
                return
            if declared>limit:
                await JSONResponse({"detail":"Request body is too large."},status_code=413)(scope,receive,send)
                return
        received=0
        responded=False
        async def limited_receive():
            nonlocal received, responded
            message=await receive()
            if message["type"]=="http.request":
                received+=len(message.get("body",b""))
                if received>limit and not responded:
                    responded=True
                    await JSONResponse({"detail":"Request body is too large."},status_code=413)(scope,receive,send)
                    return {"type":"http.disconnect"}
            return message
        await self.app(scope,limited_receive,send)

app.add_middleware(RequestSizeLimitMiddleware)

@app.get("/health")
def health(): return {"status":"ok"}

@app.middleware("http")
async def protect_production(request: Request, call_next):
    if os.getenv("CAREEROS_ENV", "local").lower()=="production" and request.url.path.startswith("/api/"):
        expected=os.getenv("CAREEROS_API_TOKEN", "")
        supplied=request.headers.get("x-careeros-token", "")
        if not expected or not hmac.compare_digest(expected,supplied):
            return JSONResponse({"detail":"Sign in with the configured CareerOS access token."},status_code=401)
    return await call_next(request)
@app.get("/",response_class=HTMLResponse)
def home(): return Path(__file__).parent.parent.parent.joinpath("static/index.html").read_text()
@app.get("/api/profile")
def profile(): return store.profile()
@app.put("/api/profile")
def update_profile(p:CandidateProfile): return store.save_profile(p)
@app.get("/api/experiences")
def experiences(): return store.get_all("experiences",Experience)
@app.post("/api/experiences")
def add_experience(x:Experience): return store.put("experiences","Experience",x)
@app.get("/api/achievements")
def achievements(): return store.get_all("achievements",Achievement)
@app.post("/api/achievements")
def add_achievement(x:Achievement):
    evidence=[store.get("evidence",Evidence,i) for i in x.evidence_ids]
    if any(item is None for item in evidence): raise HTTPException(422,"Every evidence ID must exist")
    if x.verified and (not evidence or any(not item.verified for item in evidence)):
        raise HTTPException(422,"Review all linked source records before verifying this achievement")
    return store.put("achievements","Achievement",x)
@app.patch("/api/achievements/{achievement_id}/review")
def review_achievement(achievement_id: str, review: EvidenceReview):
    item=store.get("achievements",Achievement,achievement_id)
    if not item: raise HTTPException(404,"Achievement not found")
    sources=[store.get("evidence",Evidence,i) for i in item.evidence_ids]
    if review.verified and (not sources or any(source is None or not source.verified for source in sources)):
        raise HTTPException(422,"Review every linked source before verifying this achievement")
    item.verified=review.verified
    item.verified_by="candidate" if review.verified else None
    item.verified_at=datetime.now(timezone.utc) if review.verified else None
    return store.put("achievements","Achievement",item)
@app.get("/api/evidence")
def evidence(): return store.get_all("evidence",Evidence)
@app.post("/api/evidence")
def add_evidence(x:Evidence): return store.put("evidence","Evidence",x)
@app.post("/api/jobs/check-application")
def check_existing_application(j: JobInput):
    def role_key(value: str) -> str:
        return re.sub(r"[^a-z0-9]+", "", value.casefold())
    company_key = role_key(j.company)
    title_key = role_key(j.title)
    location_key = role_key(j.location)
    applications = {item.job_id: item for item in store.applications()}
    matches = []
    for saved in store.jobs():
        if role_key(saved.company) != company_key or role_key(saved.title) != title_key:
            continue
        saved_location = role_key(saved.location)
        if location_key and saved_location and location_key != saved_location:
            continue
        application = applications.get(saved.id)
        status = application.status.value if application else "saved"
        matches.append({
            "job_id": saved.id,
            "title": saved.title,
            "company": saved.company,
            "location": saved.location,
            "url": saved.url,
            "source": saved.source,
            "status": status,
            "already_applied": status != "saved",
        })
    return {
        "matches": matches,
        "already_applied": any(item["already_applied"] for item in matches),
        "note": "A match is based on the same company and role title, with location checked when both entries include one. Review the posting before treating it as the same opening.",
    }

@app.post("/api/jobs")
def create_job(j:JobInput): return save_job(store,j)
@app.get("/api/jobs")
def jobs(): return store.jobs()
@app.post("/api/jobs/analyze")
def analyze_job(j:JobInput, method: str="tfidf"):
    if method not in {"keyword","tfidf","semantic","hybrid"}: raise HTTPException(400,"method must be keyword, tfidf, semantic or hybrid")
    try: return job_analysis(store,j,method=method)
    except RuntimeError as exc: raise HTTPException(503,str(exc))
@app.post("/api/jobs/{job_id}/analyze")
def analyze_saved(job_id:str,method: str="tfidf"):
    j=store.get("jobs",Job,job_id)
    if not j: raise HTTPException(404,"Job not found")
    if method not in {"keyword","tfidf","semantic","hybrid"}: raise HTTPException(400,"method must be keyword, tfidf, semantic or hybrid")
    try: return job_analysis(store,j,job_id,method)
    except RuntimeError as exc: raise HTTPException(503,str(exc))
@app.post("/api/jobs/{job_id}/application")
def application(job_id:str,status:ApplicationStatus=ApplicationStatus.SAVED,notes:str="",follow_up_date:date|None=None):
    if not store.get("jobs",Job,job_id): raise HTTPException(404,"Job not found")
    return store.add_application(Application(id=uid(),job_id=job_id,status=status,notes=notes,follow_up_date=follow_up_date,stage_history=[ApplicationStageEvent(status=status)]))
@app.get("/api/applications")
def applications(): return store.applications()

@app.patch("/api/applications/{application_id}")
def update_application(application_id: str, update: ApplicationUpdate):
    item=store.get("applications",Application,application_id)
    if not item: raise HTTPException(404,"Application not found")
    fields=update.model_fields_set
    if not fields: raise HTTPException(422,"Provide a status, notes, follow-up date, or interview event")
    if "status" in fields:
        if update.status is None: raise HTTPException(422,"Application status cannot be empty")
        if update.status != item.status:
            if not item.stage_history:
                item.stage_history.append(
                    ApplicationStageEvent(status=item.status, changed_at=item.updated_at, note="History begins from the saved application.")
                )
            item.stage_history.append(ApplicationStageEvent(status=update.status, note=update.notes or ""))
            item.status=update.status
    if "notes" in fields:
        if update.notes is None: raise HTTPException(422,"Use an empty string to clear application notes")
        item.notes=update.notes
    if "follow_up_date" in fields: item.follow_up_date=update.follow_up_date
    if "interview_events" in fields:
        if update.interview_events is None: raise HTTPException(422,"Interview event list cannot be null")
        known={event.id for event in item.interview_events}
        item.interview_events.extend(event for event in update.interview_events if event.id not in known)
    item.updated_at=datetime.now(timezone.utc)
    return store.add_application(item)

@app.post("/api/candidacy/review")
def candidacy_review(request: CandidacyReviewInput):
    job=request.job
    if not job.url.startswith(("https://","http://")):
        raise HTTPException(422,"Add the current official job posting URL before assessing candidacy")
    analysis=job_analysis(store,job)
    notes=[note for note in store.research_notes() if note.company.casefold()==job.company.casefold() and (not note.role or note.role.casefold()==job.title.casefold())]
    coverage={}
    today=date.today()
    try: freshness_days=max(1,min(3650,int(os.getenv("CAREEROS_RESEARCH_MAX_AGE_DAYS","90"))))
    except ValueError: freshness_days=90
    for category in ResearchCategory:
        matching=[note for note in notes if note.category==category]
        dated=[note for note in matching if note.checked_at is not None]
        current=[note for note in dated if 0<=(today-note.checked_at).days<=freshness_days]
        coverage[category.value]={
            "complete":bool(current),
            "freshness_limit_days":freshness_days,
            "stale_sources":sum(1 for note in dated if (today-note.checked_at).days>freshness_days),
            "undated_sources":len(matching)-len(dated),
            "future_dated_sources":sum(1 for note in dated if note.checked_at>today),
            "sources":[{"id":note.id,"topic":note.topic,"url":note.source_url,"source_kind":note.source_kind,"checked_at":note.checked_at,"findings":note.findings,"current":note in current} for note in matching],
        }
    missing=[key for key,value in coverage.items() if not value["complete"]]
    not_met=[gate for gate in request.hard_gates if gate.status==GateStatus.NOT_MET]
    unresolved=[gate for gate in request.hard_gates if gate.status in {GateStatus.UNKNOWN,GateStatus.PARTLY_MET}]
    verified_matches=[item for item in analysis.evidence if item.verified]
    evidence_by_id={item.id:item for item in store.get_all("evidence",Evidence)}
    evidence_sources=[{"achievement_id":item.id,"achievement":item.statement,"verified":item.verified,"sources":[{"id":evidence_by_id[source_id].id,"title":evidence_by_id[source_id].title,"url":evidence_by_id[source_id].url,"kind":evidence_by_id[source_id].kind,"recorded_at":evidence_by_id[source_id].created_at,"reviewed":evidence_by_id[source_id].verified,"reviewed_at":evidence_by_id[source_id].verified_at} for source_id in item.evidence_ids if source_id in evidence_by_id]} for item in analysis.evidence]
    if not_met:
        decision="do_not_prioritize"
        reason="At least one required qualification or practical gate is marked not met."
    elif missing:
        decision="review_incomplete"
        reason="Research is missing for one or more required source categories. Do not make a confident apply/skip recommendation yet."
    elif not request.hard_gates:
        decision="review_incomplete"
        reason="List the role's required qualifications and practical gates before making a recommendation."
    elif unresolved:
        decision="apply_as_stretch"
        reason="Some required qualifications or practical gates remain partly met or unknown."
    elif not verified_matches:
        decision="apply_as_stretch"
        reason="No matched achievement is verified in CareerOS yet."
    else:
        decision="apply"
        reason="All listed gates are marked met, the source checklist is complete, and at least one matched achievement is verified. This is not a hiring prediction."
    return {
        "decision":decision,
        "reason":reason,
        "analysis":analysis,
        "evidence_sources":evidence_sources,
        "hard_gates":[gate.model_dump(mode="json") for gate in request.hard_gates],
        "research_coverage":coverage,
        "missing_research_categories":missing,
        "verified_matched_achievements":len(verified_matches),
        "caveat":"Public reviews and profiles are incomplete and may not represent the full applicant pool or hiring process. Confirm gates from the current official job posting.",
    }
@app.get("/api/job-sources")
def job_search_sources(market: str = "global", title: str = "", location: str = "", company: str = ""):
    try:
        return {"markets": market_options(), **search_links(market, title, location, company)}
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

@app.post("/api/jobs/collect/{source}/{board}")
async def collect_jobs(source:str,board:str):
    try:
        results=await greenhouse(board) if source=="greenhouse" else await lever(board) if source=="lever" else await ashby(board) if source=="ashby" else None
        if results is None: raise HTTPException(400,"Source must be greenhouse, lever or ashby")
        slug=board.strip().rstrip('/').split('/')[-1]
        store.sync_board(source,slug,results)
        ids={external_id for _,external_id in results}
        created=[job for job in store.jobs() if job.external_id in ids]
        return {"source":source,"found":len(results),"jobs":created}
    except httpx.HTTPError as e: raise HTTPException(502,f"Could not reach job board: {e}")
@app.post("/api/resume/tailor")
def resume_tailor(j:JobInput): return tailor(store,j)
@app.post("/api/resume/compare")
def compare_resume(j: JobInput): return resume_comparison(store,j)
@app.post("/api/interview/prep")
def prepare_interview(j: JobInput):
    try: return interview_prep(store,j)
    except RuntimeError as exc: raise HTTPException(503,str(exc))
@app.post("/api/outreach/drafts")
def draft_outreach(company:str,reason:str,recipient_name:str="",recipient_role:str="",source_url:str=""):
    if len(reason.strip())<10: raise HTTPException(422,"Explain a specific, truthful reason for contacting this person")
    if not source_url.startswith(("https://","http://")): raise HTTPException(422,"Add a public source that supports the contact and reason")
    return store.add_outreach(outreach_draft(store.profile(),company,recipient_name,recipient_role,source_url,reason))
@app.get("/api/outreach")
def outreach(): return store.outreach()
@app.patch("/api/outreach/{draft_id}")
def update_outreach(draft_id:str,status:OutreachStatus,outcome:str="",follow_up_date:date|None=None):
    item=store.get("outreach",OutreachDraft,draft_id)
    if not item: raise HTTPException(404,"Draft not found")
    item.status=status; item.outcome=outcome; item.follow_up_date=follow_up_date
    if status==OutreachStatus.SENT and item.sent_at is None: item.sent_at=datetime.now(timezone.utc)
    return store.add_outreach(item)
@app.get("/api/outreach/metrics")
def metrics(): return outreach_metrics(store.outreach())
@app.post("/api/outreach/suppress")
def suppress(email:str,reason:str="user request"):
    if "@" not in email: raise HTTPException(400,"Enter a valid email address")
    store.suppress(email,reason); return {"suppressed":True}
@app.post("/api/profile/import-text")
def import_text(text:str):
    chunks=[x.strip() for x in text.splitlines() if len(x.strip())>40]
    created=[]
    for line in chunks[:100]:
        ev=Evidence(id=uid(),title="Imported candidate document",kind=EvidenceType.OTHER,excerpt=line[:1000],verified=False)
        store.put("evidence","Evidence",ev); created.append(ev)
    return {"created":len(created),"message":"Imported lines are source material only; verify them and create achievements before use."}

def validate_resume_file(data: bytes, kind: str) -> None:
    if kind=="pdf":
        if not data.startswith(b"%PDF-"):
            raise HTTPException(422,"The file extension says PDF, but the contents are not a PDF.")
        return
    if kind=="txt":
        try: data.decode("utf-8-sig")
        except UnicodeDecodeError as exc: raise HTTPException(422,"Text resumes must use UTF-8 encoding.") from exc
        return
    if kind=="docx":
        try:
            with zipfile.ZipFile(BytesIO(data)) as archive:
                files=archive.infolist()
                names={item.filename for item in files}
                expanded=sum(item.file_size for item in files)
                if len(files)>500 or expanded>40*1024*1024:
                    raise HTTPException(413,"The DOCX file expands beyond the supported size.")
                if "[Content_Types].xml" not in names or "word/document.xml" not in names:
                    raise HTTPException(422,"The file extension says DOCX, but the contents are not a Word document.")
                if any(item.flag_bits & 0x1 for item in files):
                    raise HTTPException(422,"Password-protected DOCX files are not supported.")
        except zipfile.BadZipFile as exc:
            raise HTTPException(422,"The file extension says DOCX, but the contents are not a valid Word document.") from exc


@app.post("/api/profile/resume")
async def upload_resume(file: UploadFile = File(...)):
    name=(file.filename or "").lower()
    kind="pdf" if name.endswith(".pdf") else "docx" if name.endswith(".docx") else "txt" if name.endswith(".txt") else None
    if not kind: raise HTTPException(415,"Upload a PDF, DOCX or TXT resume.")
    data=await file.read(8*1024*1024+1)
    if len(data)>8*1024*1024: raise HTTPException(413,"Resume files must be 8 MB or smaller.")
    validate_resume_file(data,kind)
    try: text=extract_resume_text(data,kind)
    except RuntimeError as e: raise HTTPException(503,str(e))
    except Exception as e: raise HTTPException(422,"The resume file could not be read. Save a valid, text-based PDF, DOCX or UTF-8 TXT file and retry.") from e
    if len(text.strip())<40: raise HTTPException(422,"No readable text found. For a scanned PDF, save a text-based copy first.")
    record=Evidence(id=uid(),title=f"Resume upload: {Path(file.filename).name}",kind=EvidenceType.RESUME,excerpt=text[:20000],verified=False)
    store.put("evidence","Evidence",record)
    return {"evidence":record,"characters_extracted":len(text),"message":"Resume text saved as unverified source material. Review it and add verified achievements before tailoring."}

@app.post("/api/resume/export/{format}")
def export_resume(format:str,j:JobInput):
    if format not in {"pdf","docx"}: raise HTTPException(400,"Format must be pdf or docx")
    package=tailor(store,j)
    try:
        data=resume_pdf(package) if format=="pdf" else resume_docx(package)
    except RuntimeError as e: raise HTTPException(503,str(e))
    media="application/pdf" if format=="pdf" else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    filename=f"careeros-{j.company.lower().replace(' ','-')}-{format}.{format}"
    return StreamingResponse(BytesIO(data),media_type=media,headers={"Content-Disposition":f'attachment; filename="{filename}"'})


@app.patch("/api/evidence/{evidence_id}/review")
def review_evidence(evidence_id: str, review: EvidenceReview):
    item=store.get("evidence",Evidence,evidence_id)
    if not item: raise HTTPException(404,"Evidence record not found")
    item.verified=review.verified
    item.verified_by="candidate" if review.verified else None
    item.verified_at=datetime.now(timezone.utc) if review.verified else None
    return store.put("evidence","Evidence",item)

@app.get("/api/backup")
def export_backup():
    return {"profile":store.profile(),"evidence":store.get_all("evidence",Evidence),"experiences":store.get_all("experiences",Experience),"achievements":store.get_all("achievements",Achievement),"jobs":store.jobs(),"applications":store.applications(),"outreach":store.outreach(),"company_research":store.research_notes(),"exported_at":datetime.now(timezone.utc)}

@app.post("/api/privacy/delete-data")
def delete_personal_data(request: DeletePersonalDataRequest):
    if not hmac.compare_digest(request.confirmation,"DELETE ALL CAREEROS DATA"):
        raise HTTPException(422,"Type DELETE ALL CAREEROS DATA exactly to confirm removal.")
    deleted=store.clear_personal_data()
    return {"deleted":True,"deleted_records":deleted,"notice":"Also remove old JSON or Docker backups and downloaded resume files if they should no longer be retained."}

@app.get("/api/jobs/rank")
def rank_saved_jobs(method: str="tfidf"):
    if method not in {"tfidf","keyword","semantic","hybrid"}: raise HTTPException(400,"method must be tfidf, keyword, semantic or hybrid")
    achievements=store.get_all("achievements",Achievement)
    ranked=[]
    for job in store.jobs():
        if not job.is_open: continue
        try:
            scores=score_achievements(job.title+" "+job.description,achievements,method)
            evidence=rank_achievements(job.title+" "+job.description,achievements,method,limit=3)
        except RuntimeError as exc: raise HTTPException(503,str(exc))
        score=round(100*max(scores.values(),default=0))
        ranked.append({"job":job,"score":score,"evidence":evidence})
    return sorted(ranked,key=lambda x:x["score"],reverse=True)

@app.post("/api/evaluation/ranking")
def evaluate_rankers(labels: RelevanceLabels):
    by_id={x.id:x for x in store.jobs()}; unknown=set(labels.relevance)-set(by_id)
    if unknown: raise HTTPException(422,"Every relevance label must refer to a saved job ID")
    unknown_families=set(labels.role_families)-set(labels.relevance)
    if unknown_families: raise HTTPException(422,"Every role family must refer to a labelled saved job ID")
    achievements=store.get_all("achievements",Achievement); output={}
    for method in ("keyword","tfidf","hybrid","semantic"):
        try:
            scored=[]
            for id in labels.relevance:
                job=by_id[id]
                evidence_score=max(score_achievements(job.title+" "+job.description,achievements,method).values(),default=0)
                scored.append((evidence_score,id))
            ranked=[id for _,id in sorted(scored,key=lambda item:(item[0],item[1]),reverse=True)]
            output[method]=evaluate(ranked,labels.relevance,labels.k)
            output[method]["by_role_family"]=evaluate_by_role_family(ranked,labels.relevance,labels.role_families,labels.k)
        except RuntimeError as exc: output[method]={"available":False,"detail":str(exc)}
    distribution={str(level):sum(value==level for value in labels.relevance.values()) for level in (0,1,2,3)}
    distribution.update({str(score):sum(value==score for value in labels.relevance.values()) for score in sorted(set(labels.relevance.values())) if score not in (0,1,2,3)})
    return {"results":output,"sample_size":len(labels.relevance),"role_family_labels":len(labels.role_families),"label_distribution":distribution,"note":"Scores may use decimals from 0 to 3. Precision and recall count any score above 0 as relevant, while NDCG uses the full graded score. Unlabelled roles are excluded from family metrics. Fewer than 30 varied roles is an initial check, not validation. Report results by role family and review errors manually."}


@app.get("/api/digest")
def daily_digest(days: int=1):
    if days<1 or days>30: raise HTTPException(400,"days must be from 1 to 30")
    cutoff=datetime.now(timezone.utc)-timedelta(days=days)
    rows=[]
    for job in store.jobs():
        if not job.is_open or job.created_at.replace(tzinfo=timezone.utc)<cutoff: continue
        report=job_analysis(store,job,job.id)
        rows.append({"job":job,"fit_score":report.fit_score,"strengths":report.strengths,"gaps":report.gaps})
    rows.sort(key=lambda row:(row["fit_score"],row["job"].created_at),reverse=True)
    return {"created_at":datetime.now(timezone.utc),"window_days":days,"new_jobs":len(rows),"opportunities":rows[:25],"notice":"Digest includes open roles first seen in CareerOS during the selected time window. A source posting date is shown separately when available. Import boards first; no automatic email is sent."}


@app.post("/api/discovery/refresh")
async def refresh_discovery():
    return await refresh(store)


@app.post("/api/research")
def add_research_note(note: CompanyResearchNote):
    if not note.source_url.startswith(("https://", "http://")): raise HTTPException(422,"Use a complete public source URL")
    return store.put("company_research","CompanyResearchNote",note)

@app.get("/api/research")
def research_notes(company: str | None=None):
    rows=store.research_notes()
    return [row for row in rows if not company or row.company.casefold()==company.casefold()]

@app.get("/api/career/skill-gaps")
def skill_gaps():
    jobs=store.jobs(); achievements=store.get_all("achievements",Achievement)
    known={skill.casefold() for achievement in achievements for skill in achievement.skills}
    terms=["python","pytorch","tensorflow","jax","scikit-learn","sql","docker","kubernetes","aws","gcp","cuda","distributed training","mlops","model evaluation","llm evaluation","physics-informed neural networks","cfd","numerical methods","simulation","graph neural networks"]
    gaps=[]
    for term in terms:
        frequency=sum(1 for job in jobs if term in (job.title+" "+job.description).casefold())
        if frequency and term.casefold() not in known:
            gaps.append({"skill":term,"roles_mentioning":frequency,"project_idea":f"Build a small, measurable project that demonstrates {term} on an engineering dataset and record the result as evidence."})
    return {"saved_roles":len(jobs),"gaps":sorted(gaps,key=lambda row:row["roles_mentioning"],reverse=True)[:15],"note":"Gap counts reflect saved job descriptions, not a complete market survey. Add a skill to a verified achievement only after you have demonstrated it."}


@app.post("/api/github/ingest")
async def ingest_github_repository(item: GitHubRepositoryInput):
    try: result=await github_readme(item.owner,item.repository)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code==404: raise HTTPException(404,"Repository is private, missing, or has no README")
        if exc.response.status_code==403: raise HTTPException(429,"GitHub public API limit reached. Add GITHUB_TOKEN to the server environment and try later.")
        raise HTTPException(502,"GitHub did not return the repository README")
    except (httpx.HTTPError,ValueError) as exc: raise HTTPException(502,str(exc))
    source=result["url"]
    prior=next((record for record in store.get_all("evidence",Evidence) if record.url==source),None)
    record=Evidence(id=prior.id if prior else uid(),title=f"GitHub README: {item.owner}/{item.repository}",kind=EvidenceType.GITHUB,url=source,excerpt=result["text"][:20000],verified=False)
    store.put("evidence","Evidence",record)
    return {"evidence":record,"characters_imported":len(result["text"]),"message":"Repository README saved as unverified evidence. Review the source and create specific achievements manually."}


@app.post("/api/workflows/application")
def application_workflow(job: JobInput):
    try: return run_application_workflow(store,job)
    except RuntimeError as exc: raise HTTPException(503,str(exc))
