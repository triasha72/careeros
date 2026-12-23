from datetime import datetime, timezone, date
from .models import *
from .store import Store, uid
from .matching import analyze

def job_analysis(store:Store, job:JobInput, job_id=None):
    return JobAnalysis(**analyze(job.title,job.company,job.description,store.get_all("achievements",Achievement),job_id))

def save_job(store:Store, inp:JobInput):
    job=Job(id=uid(),**inp.model_dump()); return store.add_job(job)

def tailor(store:Store,job:JobInput):
    analysis=job_analysis(store,job)
    selected=analysis.evidence
    bullets=[]
    for a in selected:
        bullets.append({"text":a.statement,"achievement_id":a.id,"evidence_ids":a.evidence_ids,"verified":a.verified})
    return {"profile":store.profile(),"job":job,"analysis":analysis,"resume":{"headline":job.title,"summary":store.profile().summary,"skills":analysis.matched_skills,"experience":bullets,"warning":"Review every detail before use. Seeded candidate records are unverified examples."}}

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
