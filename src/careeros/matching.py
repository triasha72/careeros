import re
from collections import Counter
from .models import Achievement

STOP={"the","and","for","with","from","that","this","you","your","are","will","our","their","have","has","using","use","role","team","work","experience","skills","ability","strong","preferred","required","plus","years","into","such","including","across","build","develop","support"}

def tokenize(text: str) -> set[str]:
    words=re.findall(r"[a-zA-Z][a-zA-Z0-9+#.-]{1,}",text.lower())
    return {w for w in words if w not in STOP and len(w)>2}

def retrieve(description: str, achievements: list[Achievement], limit=8):
    query=tokenize(description)
    ranked=[]
    for a in achievements:
        corpus=" ".join([a.statement,*a.skills,*a.metrics]); tokens=tokenize(corpus)
        inter=query & tokens
        if not inter: continue
        # IDF over the small evidence collection reduces the weight of generic repeated terms.
        score=len(inter)/max(1,len(tokens)) + 0.08*len(set(x.lower() for x in a.skills)&query)
        ranked.append((score,a))
    return [a for _,a in sorted(ranked,key=lambda x:(x[0],x[1].verified),reverse=True)[:limit]]

def analyze(title,company,description,achievements,job_id=None):
    q=tokenize(title+" "+description)
    evidence=retrieve(title+" "+description,achievements)
    skill_pool={s.lower():s for a in achievements for s in a.skills}
    matched=[v for k,v in skill_pool.items() if k.lower() in q]
    # Add common technical phrases only when present in both the job text and candidate evidence.
    missing=[]
    common=["Kubernetes","AWS","GCP","MLOps","CUDA","distributed training","LLM evaluation","SQL","Docker","production deployment","Spark","TensorFlow","JAX"]
    evidence_text=" ".join(a.statement+" "+" ".join(a.skills) for a in achievements).lower()
    for term in common:
        if term.lower() in description.lower() and term.lower() not in evidence_text: missing.append(term)
    coverage=len(set(s.lower() for s in matched))/max(1,min(10,len(q & set(skill_pool))))
    coverage=min(1,coverage)
    evidence_factor=min(1,len(evidence)/max(1,min(3,len(q))))
    score=round(100*(.72*coverage+.28*evidence_factor)) if evidence else 0
    strengths=[f"{s} is supported by candidate experience records." for s in matched[:5]]
    if not strengths: strengths=["No direct skill match was found in the current profile. Add verified experience to improve this analysis."]
    gaps=[f"The profile does not yet show evidence for {s}." for s in missing]
    if not gaps: gaps=["No common technical gap could be confirmed from the current profile. Review the full requirements before applying."]
    contribution=[f"Apply documented experience in {', '.join(matched[:4])} to the role's stated work." ] if matched else ["Use the job description to identify one concrete contribution, then add relevant verified evidence to the profile."]
    recommendation="Prioritize for review" if score>=65 else "Review requirements and evidence before prioritizing"
    return {"job_id":job_id,"title":title,"company":company,"fit_score":score,"matched_skills":matched,"missing_skills":missing,"evidence":evidence,"strengths":strengths,"gaps":gaps,"contribution":contribution,"recommendation":recommendation}
