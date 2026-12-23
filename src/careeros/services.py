from datetime import datetime, timezone, date
from io import BytesIO
from .models import *
from .store import Store, uid
from .matching import analyze

def job_analysis(store:Store, job:JobInput, job_id=None, method="tfidf"):
    result=analyze(job.title,job.company,job.description,store.get_all("achievements",Achievement),job_id,method)
    result["score_method"]=f"{method.upper()} retrieval with evidence coverage"
    return JobAnalysis(**result)

def save_job(store:Store, inp:JobInput):
    job=Job(id=uid(),**inp.model_dump()); return store.add_job(job)

def tailor(store:Store,job:JobInput):
    analysis=job_analysis(store,job)
    selected=analysis.evidence
    bullets=[]
    for a in selected:
        bullets.append({"text":a.statement,"achievement_id":a.id,"evidence_ids":a.evidence_ids,"verified":a.verified})
    evidence_by_id={item.id:item for item in store.get_all("evidence",Evidence)}
    claim_checks=[]
    for item in bullets:
        sources=[evidence_by_id[source] for source in item["evidence_ids"] if source in evidence_by_id]
        claim_checks.append({
            "achievement_id":item["achievement_id"],
            "claim":item["text"],
            "supported":bool(item["evidence_ids"]) and len(sources)==len(item["evidence_ids"]),
            "verified":item["verified"],
            "sources":[{"id":source.id,"title":source.title,"url":source.url,"kind":source.kind,"recorded_at":source.created_at,"reviewed":source.verified,"reviewed_at":source.verified_at} for source in sources],
            "review_required":not item["verified"] or not sources or any(not source.verified for source in sources),
        })
    ready=bool(claim_checks) and all(c["supported"] and not c["review_required"] for c in claim_checks)
    workflow=[{"step":"Candidate evidence retrieval","status":"complete","detail":f"Selected {len(selected)} achievement records."},{"step":"Fit review","status":"complete","detail":f"Explainable baseline score: {analysis.fit_score}/100."},{"step":"Resume drafting","status":"complete","detail":f"Prepared {len(bullets)} evidence-linked bullets."},{"step":"Claim check","status":"ready_for_candidate_review" if ready else "needs_review","detail":f"{sum(c['supported'] for c in claim_checks)} of {len(claim_checks)} bullets have source records; review each linked source before use."}]
    return {"profile":store.profile(),"job":job,"analysis":analysis,"workflow":workflow,"claim_checks":claim_checks,"resume":{"headline":job.title,"summary":store.profile().summary,"skills":analysis.matched_skills,"experience":bullets,"warning":"Review each claim against its linked source before exporting or using this draft. Unsupported claims need evidence; unverified claims need your review."}}

def resume_comparison(store: Store, job: JobInput):
    """Show which saved candidate records a role-specific draft uses or omits."""
    draft=tailor(store,job)
    achievements=store.get_all("achievements",Achievement)
    selected={item["achievement_id"] for item in draft["resume"]["experience"]}
    profile=store.profile()
    return {
        "job":job,
        "before":{"headline":profile.headline,"summary":profile.summary,"skills":profile.skills,"achievements":[{"id":item.id,"statement":item.statement,"skills":item.skills,"verified":item.verified} for item in achievements]},
        "after":draft["resume"],
        "changes":{"headline":{"before":profile.headline,"after":job.title},"summary":{"before":profile.summary,"after":profile.summary,"changed":False},"skills_added":draft["analysis"].matched_skills,"skills_not_selected":[skill for skill in profile.skills if skill.casefold() not in {value.casefold() for value in draft["analysis"].matched_skills}],"achievements_selected":[item for item in achievements if item.id in selected],"achievements_not_selected":[item for item in achievements if item.id not in selected]},
        "claim_checks":draft["claim_checks"],
        "review_required":True,
        "notice":"This comparison shows selection changes only. It does not rewrite achievement wording or verify claims; review every source and wording before use.",
    }

def interview_prep(store: Store, job: JobInput):
    """Create evidence-led practice prompts without inventing candidate answers."""
    analysis=job_analysis(store,job)
    prompts=[]
    for achievement in analysis.evidence[:5]:
        prompts.append({"type":"evidence","question":f"Walk me through this work: {achievement.statement}","evidence_id":achievement.id,"evidence":achievement.statement,"verified":achievement.verified,"follow_ups":["What was your specific contribution?","How did you evaluate the result?","What trade-offs or limitations did you encounter?"],"answer":"Prepare your own answer from the linked source; CareerOS does not fill in results or personal details."})
    for gap in analysis.gaps[:5]:
        prompts.append({"type":"gap","question":f"How would you address this requirement? {gap}","evidence_id":None,"evidence":None,"verified":False,"follow_ups":["What related experience can you honestly point to?","What would you need to learn or verify?"],"answer":"State the gap plainly, then explain only relevant transferable experience and a concrete learning plan."})
    return {"job":{"title":job.title,"company":job.company,"url":job.url},"fit_score":analysis.fit_score,"prompts":prompts,"notice":"Practice guide based on the job description and saved candidate records. It is not a prediction of interview questions. Do not present an unverified achievement as confirmed."}

def outreach_draft(profile:CandidateProfile,company:str,recipient_name:str,recipient_role:str,source_url:str,reason:str):
    name=recipient_name.strip() or "there"
    evidence="; ".join(profile.skills[:3])
    body=f"Hi {name},\n\nI’m an aerospace engineer focused on applied and scientific machine learning. I’m reaching out because {reason.strip()}\n\nMy background includes {evidence}. I’d value your perspective on the team’s work and what experience is most useful for roles at {company}. If you’re open to a brief conversation, would you have 15 minutes in the coming weeks?\n\nBest,\n{profile.name}"
    return OutreachDraft(id=uid(),company=company,recipient_name=recipient_name,recipient_role=recipient_role,source_url=source_url,why_relevant=reason,subject=f"Question about {company} and {recipient_role or 'your team'}",body=body)

def outreach_metrics(items):
    sent=[x for x in items if x.status in {OutreachStatus.SENT,OutreachStatus.REPLIED,OutreachStatus.FOLLOW_UP,OutreachStatus.CLOSED} or x.sent_at]
    n=len(sent)
    if not n: return {"sent":0,"responses":0,"positive":0,"referrals":0,"interviews":0,"response_rate":None,"positive_response_rate":None,"referral_rate":None,"interview_conversion":None,"small_sample":True}
    def count(words): return sum(1 for x in sent if any(w in x.outcome.lower() for w in words))
    responses=sum(1 for x in sent if x.status==OutreachStatus.REPLIED or x.outcome)
    positive=count(["positive","interested","yes","conversation"]); referrals=count(["referral"]); interviews=count(["interview"])
    pct=lambda n: round(n/len(sent)*100,1)
    return {"sent":n,"responses":responses,"positive":positive,"referrals":referrals,"interviews":interviews,"response_rate":pct(responses),"positive_response_rate":pct(positive),"referral_rate":pct(referrals),"interview_conversion":pct(interviews),"small_sample":n<20}


def extract_resume_text(data: bytes, kind: str) -> str:
    if kind == "txt":
        return data.decode("utf-8-sig", errors="replace")
    if kind == "pdf":
        try:
            import fitz
        except ImportError as exc:
            raise RuntimeError("PDF reading needs the optional document packages. Install with: pip install -e '.[docs]'") from exc
        with fitz.open(stream=data, filetype="pdf") as document:
            return "\n".join(page.get_text("text") for page in document)
    if kind == "docx":
        try:
            from docx import Document
        except ImportError as exc:
            raise RuntimeError("DOCX reading needs the optional document packages. Install with: pip install -e '.[docs]'") from exc
        document = Document(BytesIO(data))
        return "\n".join(p.text for p in document.paragraphs)
    raise ValueError("Unsupported resume type")


def resume_pdf(package: dict) -> bytes:
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from xml.sax.saxutils import escape
    except ImportError as exc:
        raise RuntimeError("PDF export needs the optional document packages. Install with: pip install -e '.[docs]'") from exc
    output=BytesIO(); doc=SimpleDocTemplate(output,pagesize=letter,rightMargin=52,leftMargin=52,topMargin=48,bottomMargin=48)
    styles=getSampleStyleSheet(); p=package["profile"]; r=package["resume"]
    story=[Paragraph(escape(p.name),styles["Title"]),Paragraph(escape(r["headline"]),styles["Heading2"]),Paragraph(escape(p.summary),styles["BodyText"]),Spacer(1,12)]
    if r["skills"]:
        story.extend([Paragraph("Skills",styles["Heading2"]),Paragraph(escape(" • ".join(r["skills"])),styles["BodyText"]),Spacer(1,8)])
    story.append(Paragraph("Relevant experience",styles["Heading2"]))
    for item in r["experience"]:
        story.append(Paragraph("• "+escape(item["text"]),styles["BodyText"]))
        story.append(Paragraph("Evidence status: "+("verified" if item["verified"] else "needs review"),styles["Italic"]))
        story.append(Spacer(1,5))
    story.append(Spacer(1,12)); story.append(Paragraph("Draft generated by CareerOS. Confirm all details and evidence before use.",styles["Italic"]))
    doc.build(story); return output.getvalue()


def resume_docx(package: dict) -> bytes:
    try:
        from docx import Document
    except ImportError as exc:
        raise RuntimeError("DOCX export needs the optional document packages. Install with: pip install -e '.[docs]'") from exc
    doc=Document(); p=package["profile"]; r=package["resume"]
    doc.add_heading(p.name,0); doc.add_heading(r["headline"],2); doc.add_paragraph(p.summary)
    if r["skills"]:
        doc.add_heading("Skills",2); doc.add_paragraph(" · ".join(r["skills"]))
    doc.add_heading("Relevant experience",2)
    for item in r["experience"]:
        para=doc.add_paragraph(style="List Bullet"); para.add_run(item["text"])
        para.add_run("  ["+("verified" if item["verified"] else "needs review")+"]").italic=True
    doc.add_paragraph("Draft generated by CareerOS. Confirm all details and evidence before use.")
    output=BytesIO(); doc.save(output); return output.getvalue()
