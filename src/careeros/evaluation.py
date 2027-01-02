"""Offline ranking metrics for manually reviewed job relevance labels."""
from math import isfinite, log2


def precision_at_k(ranked_ids: list[str], relevant_ids: set[str], k: int) -> float:
    if k <= 0: raise ValueError("k must be positive")
    return sum(x in relevant_ids for x in ranked_ids[:k]) / k


def recall_at_k(ranked_ids: list[str], relevant_ids: set[str], k: int) -> float:
    if k <= 0: raise ValueError("k must be positive")
    return sum(x in relevant_ids for x in ranked_ids[:k]) / len(relevant_ids) if relevant_ids else 0.0


def ndcg_at_k(ranked_ids: list[str], relevance: dict[str, float], k: int) -> float:
    if k <= 0: raise ValueError("k must be positive")
    if any(not isfinite(score) or score < 0 or score > 3 for score in relevance.values()):
        raise ValueError("relevance scores must be finite numbers from 0 to 3")
    dcg=sum((2**relevance.get(item,0)-1)/log2(i+2) for i,item in enumerate(ranked_ids[:k]))
    ideal=sorted(relevance.values(),reverse=True)[:k]
    idcg=sum((2**rel-1)/log2(i+2) for i,rel in enumerate(ideal))
    return dcg/idcg if idcg else 0.0


def evaluate(ranked_ids: list[str], relevance: dict[str,float], k=5):
    relevant={item for item,score in relevance.items() if score>0}
    return {"precision_at_k":precision_at_k(ranked_ids,relevant,k),"recall_at_k":recall_at_k(ranked_ids,relevant,k),"ndcg_at_k":ndcg_at_k(ranked_ids,relevance,k),"k":k,"labelled_jobs":len(relevance)}


def evaluate_by_role_family(ranked_ids: list[str], relevance: dict[str, float], role_families: dict[str, str], k: int = 5):
    """Return metrics for each explicitly labelled family without filling missing labels."""
    unknown = set(role_families) - set(relevance)
    if unknown:
        raise ValueError("role-family labels must refer to roles with relevance labels")
    groups = {}
    for job_id, family in role_families.items():
        family_name = family.strip()
        if family_name:
            groups.setdefault(family_name, {})[job_id] = relevance[job_id]
    output = {}
    for family, labels in sorted(groups.items()):
        family_k = min(k, len(labels))
        output[family] = evaluate([job_id for job_id in ranked_ids if job_id in labels], labels, family_k)
    return output
