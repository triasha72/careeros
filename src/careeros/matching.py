"""Explainable candidate/job retrieval with keyword and TF-IDF baselines."""
import math
import re
from functools import lru_cache
from collections import Counter
from .models import Achievement

STOP={"the","and","for","with","from","that","this","you","your","are","will","our","their","have","has","using","use","role","team","work","experience","skills","ability","strong","preferred","required","plus","years","into","such","including","across","build","develop","support"}

def tokenize(text: str) -> list[str]:
    words=re.findall(r"[a-zA-Z][a-zA-Z0-9+#.-]{1,}",text.lower())
    return [w for w in words if w not in STOP and len(w)>2]

def _achievement_text(a: Achievement) -> str:
    return " ".join([a.statement,*a.skills,*a.metrics])

@lru_cache(maxsize=2)
def _semantic_model(name):
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise RuntimeError("Semantic matching is optional. Install it with: pip install -e '.[semantic]'") from exc
    return SentenceTransformer(name,device="cpu")

@lru_cache(maxsize=4)
def _semantic_corpus(model_name: str, texts: tuple[str,...]):
    model=_semantic_model(model_name)
    return model.encode(list(texts),normalize_embeddings=True,convert_to_numpy=True,show_progress_bar=False)

def score_achievements(description: str, achievements: list[Achievement], method="tfidf"):
    if method=="hybrid":
        keyword=score_achievements(description,achievements,"keyword")
        tfidf=score_achievements(description,achievements,"tfidf")
        return {key:(keyword.get(key,0.0)+tfidf.get(key,0.0))/2 for key in keyword.keys()|tfidf.keys()}
    if method not in {"tfidf","keyword","semantic"}: raise ValueError("method must be keyword, tfidf, semantic or hybrid")
    if method=="semantic":
        import os
        model_name=os.getenv("CAREEROS_EMBEDDING_MODEL","sentence-transformers/all-MiniLM-L6-v2")
        texts=tuple(_achievement_text(a) for a in achievements)
        if not texts: return {}
        model=_semantic_model(model_name)
        query=model.encode([description],normalize_embeddings=True,convert_to_numpy=True,show_progress_bar=False)[0]
        matrix=_semantic_corpus(model_name,texts)
        return {a.id:float(score) for a,score in zip(achievements,matrix @ query)}
    query=Counter(tokenize(description)); docs=[Counter(tokenize(_achievement_text(a))) for a in achievements]
    df=Counter(token for doc in docs for token in doc); n=max(1,len(docs)); scores={}
    for a,doc in zip(achievements,docs):
        if method=="keyword":
            score=sum(min(query[t],doc[t]) for t in query.keys()&doc.keys())/max(1,sum(query.values()))
        else:
            vocab=query.keys()&doc.keys()
            qweights={t:(1+math.log(v))*math.log((n+1)/(df[t]+1)+1) for t,v in query.items()}
            dweights={t:(1+math.log(v))*math.log((n+1)/(df[t]+1)+1) for t,v in doc.items()}
            dot=sum(qweights[t]*dweights[t] for t in vocab)
            qnorm=math.sqrt(sum(x*x for x in qweights.values())) or 1
            dnorm=math.sqrt(sum(x*x for x in dweights.values())) or 1
            score=dot/(qnorm*dnorm)
        scores[a.id]=score
    return scores

def rank_achievements(description: str, achievements: list[Achievement], method="tfidf", limit=8):
    scores=score_achievements(description,achievements,method)
    lookup={a.id:a for a in achievements}
    return [lookup[id] for id,score in sorted(scores.items(),key=lambda item:(item[1],lookup[item[0]].verified),reverse=True) if score>0][:limit]

def retrieve(description: str, achievements: list[Achievement], limit=8):
    return rank_achievements(description,achievements,"tfidf",limit)

def analyze(title,company,description,achievements,job_id=None,method="tfidf"):
    query_text=title+" "+description
    q=set(tokenize(query_text))
    scores=score_achievements(query_text,achievements,method)
    evidence=rank_achievements(query_text,achievements,method)
    evidence_matches=[]
    for item in evidence:
        terms=sorted(q & set(tokenize(_achievement_text(item))))
        evidence_matches.append({
            "achievement_id":item.id,
            "retrieval_score":float(scores.get(item.id,0.0)),
            "matching_terms":terms,
            "evidence_ids":list(item.evidence_ids),
            "verified":item.verified,
            "review_note":"Verified in the candidate record; still confirm this evidence fits the posting." if item.verified else "Candidate evidence has not been verified. Review its source before using it.",
        })
    skill_pool={s.lower():s for a in achievements for s in a.skills}
    matched=[v for k,v in skill_pool.items() if set(tokenize(k))<=q]
    common=["Kubernetes","AWS","GCP","MLOps","CUDA","distributed training","LLM evaluation","SQL","Docker","production deployment","Spark","TensorFlow","JAX"]
    evidence_text=" ".join(a.statement+" "+" ".join(a.skills) for a in achievements).lower()
    missing=[term for term in common if term.lower() in description.lower() and term.lower() not in evidence_text]
    job_terms={t for t in q if len(t)>2}; candidate_terms={t for a in achievements for t in tokenize(_achievement_text(a))}
    coverage=len(job_terms&candidate_terms)/max(1,len(job_terms))
    evidence_factor=min(1,len(evidence)/3)
    score=round(100*(.72*coverage+.28*evidence_factor)) if evidence else 0
    strengths=[f"{s} appears in candidate experience records." for s in matched[:5]] or ["No direct skill match was found in the current profile."]
    gaps=[f"The profile does not yet show evidence for {s}." for s in missing] or ["Review the full requirements; the current profile cannot confirm additional gaps."]
    contribution=[f"Apply documented experience in {', '.join(matched[:4])} to the role's stated work."] if matched else ["Identify a concrete contribution and add relevant evidence to the profile before using this analysis."]
    return {"job_id":job_id,"title":title,"company":company,"fit_score":score,"matched_skills":matched,"missing_skills":missing,"evidence":evidence,"evidence_matches":evidence_matches,"score_limitations":"Text overlap and the number of retrieved records are a first-pass aid. They do not confirm qualification, context, or job fit.","strengths":strengths,"gaps":gaps,"contribution":contribution,"recommendation":"Prioritize for review" if score>=65 else "Review requirements and evidence before prioritizing"}
