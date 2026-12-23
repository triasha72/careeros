from contextlib import asynccontextmanager
from datetime import date, datetime, timezone
from pathlib import Path
from io import BytesIO
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from fastapi.responses import HTMLResponse
import httpx
from .models import *
from .store import Store, uid
from .services import job_analysis, save_job, tailor, outreach_draft, outreach_metrics, resume_pdf, resume_docx, extract_resume_text
from .collectors import greenhouse, lever

store=Store()
@asynccontextmanager
async def lifespan(app):
    store.init(); yield
app=FastAPI(title="CareerOS",description="Evidence-backed career intelligence, job matching and application tracking.",version="0.1.0",lifespan=lifespan)

@app.get("/health")
def health(): return {"status":"ok"}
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
def add_achievement(x:Achievement): return store.put("achievements","Achievement",x)
@app.get("/api/evidence")
def evidence(): return store.get_all("evidence",Evidence)
@app.post("/api/evidence")
def add_evidence(x:Evidence): return store.put("evidence","Evidence",x)
@app.post("/api/jobs")
def create_job(j:JobInput): return save_job(store,j)
@app.get("/api/jobs")
def jobs(): return store.jobs()
@app.post("/api/jobs/analyze")
def analyze_job(j:JobInput): return job_analysis(store,j)
@app.post("/api/jobs/{job_id}/analyze")
def analyze_saved(job_id:str):
    j=store.get("jobs",Job,job_id)
    if not j: raise HTTPException(404,"Job not found")
    return job_analysis(store,j,job_id)
@app.post("/api/jobs/{job_id}/application")
def application(job_id:str,status:ApplicationStatus=ApplicationStatus.SAVED,notes:str="",follow_up_date:date|None=None):
    if not store.get("jobs",Job,job_id): raise HTTPException(404,"Job not found")
    return store.add_application(Application(id=uid(),job_id=job_id,status=status,notes=notes,follow_up_date=follow_up_date))
@app.get("/api/applications")
def applications(): return store.applications()
@app.post("/api/jobs/collect/{source}/{board}")
async def collect_jobs(source:str,board:str):
    try:
        results=await greenhouse(board) if source=="greenhouse" else await lever(board) if source=="lever" else None
        if results is None: raise HTTPException(400,"Source must be greenhouse or lever")
        created=[]
        for inp,eid in results:
            created.append(store.add_job(Job(id=uid(),external_id=eid,**inp.model_dump())))
        return {"source":source,"found":len(results),"jobs":created}
    except httpx.HTTPError as e: raise HTTPException(502,f"Could not reach job board: {e}")
@app.post("/api/resume/tailor")
def resume_tailor(j:JobInput): return tailor(store,j)
@app.post("/api/outreach/drafts")
def draft_outreach(company:str,reason:str,recipient_name:str="",recipient_role:str="",source_url:str=""):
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


@app.post("/api/profile/resume")
async def upload_resume(file: UploadFile = File(...)):
    name=(file.filename or "").lower()
    kind="pdf" if name.endswith(".pdf") else "docx" if name.endswith(".docx") else "txt" if name.endswith(".txt") else None
    if not kind: raise HTTPException(415,"Upload a PDF, DOCX or TXT resume.")
    data=await file.read(8*1024*1024+1)
    if len(data)>8*1024*1024: raise HTTPException(413,"Resume files must be 8 MB or smaller.")
    try: text=extract_resume_text(data,kind)
    except RuntimeError as e: raise HTTPException(503,str(e))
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
