"""A controlled LangGraph workflow for evidence-grounded application prep."""
from typing import TypedDict, Any
from .matching import analyze
from .models import Achievement, CandidateProfile, CompanyResearchNote, Evidence, JobInput

class ApplicationState(TypedDict, total=False):
    job: dict[str,Any]
    profile: dict[str,Any]
    achievements: list[dict[str,Any]]
    evidence: list[dict[str,Any]]
    company_notes: list[dict[str,Any]]
    analysis: dict[str,Any]
    resume: dict[str,Any]
    claim_checks: list[dict[str,Any]]
    trace: list[dict[str,str]]

def build_application_graph(store):
    try:
        from langgraph.graph import StateGraph, START, END
    except ImportError as exc:
        raise RuntimeError("The workflow needs LangGraph. Install with: pip install -e '.[agents]'") from exc

    def candidate_knowledge(state: ApplicationState):
        profile=store.profile(); achievements=store.get_all("achievements",Achievement); evidence=store.get_all("evidence",Evidence)
        return {"profile":profile.model_dump(mode="json"),"achievements":[a.model_dump(mode="json") for a in achievements],"evidence":[e.model_dump(mode="json") for e in evidence],"trace":[{"step":"Candidate knowledge","status":"complete","detail":f"Loaded {len(achievements)} achievement records and {len(evidence)} sources."}]}

    def company_research(state: ApplicationState):
        notes=[x for x in store.research_notes() if x.company.casefold()==state["job"]["company"].casefold()]
        return {"company_notes":[x.model_dump(mode="json") for x in notes],"trace":state["trace"]+[{"step":"Company research","status":"complete" if notes else "needs_input","detail":f"Found {len(notes)} source-linked notes; no company facts were invented."}]}

    def candidate_evaluation(state: ApplicationState):
        job=JobInput.model_validate(state["job"]); achievements=[Achievement.model_validate(x) for x in state["achievements"]]
        report=analyze(job.title,job.company,job.description,achievements)
        report["score_method"]="TF-IDF retrieval and evidence coverage"
        return {"analysis":report,"trace":state["trace"]+[{"step":"Candidate evaluation","status":"complete","detail":f"Fit review produced {report['fit_score']}/100 with {len(report['evidence'])} linked records."}]}

    def resume_engineering(state: ApplicationState):
        selected=state["analysis"]["evidence"]
        bullets=[{"text":a["statement"],"achievement_id":a["id"],"evidence_ids":a["evidence_ids"],"verified":a["verified"]} for a in selected]
        p=state["profile"]
        resume={"headline":state["job"]["title"],"summary":p["summary"],"skills":state["analysis"]["matched_skills"],"experience":bullets}
        return {"resume":resume,"trace":state["trace"]+[{"step":"Resume engineering","status":"complete","detail":f"Drafted {len(bullets)} bullets from candidate records."}]}

    def verification(state: ApplicationState):
        evidence_ids={x["id"] for x in state["evidence"]}
        checks=[{"achievement_id":b["achievement_id"],"supported":bool(b["evidence_ids"]) and all(e in evidence_ids for e in b["evidence_ids"]),"verified":b["verified"],"evidence_ids":b["evidence_ids"]} for b in state["resume"]["experience"]]
        all_supported=all(c["supported"] for c in checks)
        return {"claim_checks":checks,"trace":state["trace"]+[{"step":"Claim verification","status":"approved" if all_supported else "needs_review","detail":f"{sum(c['supported'] for c in checks)} of {len(checks)} bullets have a source record; human review is still required."}]}

    graph=StateGraph(ApplicationState)
    graph.add_node("candidate_knowledge",candidate_knowledge)
    graph.add_node("company_research",company_research)
    graph.add_node("candidate_evaluation",candidate_evaluation)
    graph.add_node("resume_engineering",resume_engineering)
    graph.add_node("verification",verification)
    graph.add_edge(START,"candidate_knowledge")
    graph.add_edge("candidate_knowledge","company_research")
    graph.add_edge("company_research","candidate_evaluation")
    graph.add_edge("candidate_evaluation","resume_engineering")
    graph.add_edge("resume_engineering","verification")
    graph.add_edge("verification",END)
    return graph.compile()

def run_application_workflow(store, job: JobInput):
    graph=build_application_graph(store)
    return graph.invoke({"job":job.model_dump(mode="json"),"trace":[]})
