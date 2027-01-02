from fastapi.testclient import TestClient
from careeros.api import app
from careeros.store import Store
from careeros.models import Achievement, Evidence, EvidenceType
from careeros.services import outreach_metrics
from careeros.models import OutreachDraft, OutreachStatus
from datetime import datetime, timezone

def test_hybrid_analysis_and_claim_grounding(tmp_path, monkeypatch):
    monkeypatch.setenv('CAREEROS_DB',str(tmp_path/'test.db'))
    from careeros.store import Store as NewStore, uid
    s=NewStore(); s.seed()
    j={'title':'Scientific ML Engineer','company':'Example','description':'We need Python, PyTorch, scientific machine learning and simulation experience.'}
    from careeros.services import job_analysis
    a=job_analysis(s,__import__('careeros.models',fromlist=['JobInput']).JobInput(**j))
    assert a.fit_score > 0 and a.evidence
    assert all(not e.verified for e in a.evidence)
    assert a.evidence_matches
    assert all(match.review_note and match.evidence_ids == a.evidence[index].evidence_ids for index, match in enumerate(a.evidence_matches))
    assert a.score_limitations

def test_job_save_and_outreach_suppression(tmp_path, monkeypatch):
    monkeypatch.setenv('CAREEROS_DB',str(tmp_path/'test.db'))
    from careeros.store import Store as NewStore
    from careeros.models import JobInput, Application, OutreachStatus
    from careeros.services import save_job, outreach_draft
    s=NewStore(); s.seed(); job=save_job(s,JobInput(title='ML Engineer',company='Acme',description='Python and machine learning engineering experience required.'))
    s.add_application(Application(id='a1',job_id=job.id)); assert len(s.applications())==1
    o=outreach_draft(s.profile(),'Acme','','Engineering Manager','https://example.com/team','The team works on simulation.')
    s.add_outreach(o); assert len(s.outreach())==1
    s.suppress('person@example.com'); assert s.is_suppressed('PERSON@example.com')

def test_health_route():
    with TestClient(app) as c: assert c.get('/health').json()=={'status':'ok'}

def test_small_sample_is_flagged():
    o=OutreachDraft(id='x',company='A',why_relevant='role',subject='Hello',body='Hi',status=OutreachStatus.SENT,sent_at=datetime.now(timezone.utc))
    assert outreach_metrics([o])['small_sample'] is True

def test_resume_text_ingestion_txt():
    from careeros.services import extract_resume_text
    assert extract_resume_text(b"Candidate\nPython experience", "txt").startswith("Candidate")

def test_ranking_metrics():
    from careeros.evaluation import evaluate
    result=evaluate(["a","b","c"],{"a":3,"b":0,"c":1},k=2)
    assert result["precision_at_k"] == 0.5
    assert 0 < result["recall_at_k"] <= 1
    assert 0 < result["ndcg_at_k"] <= 1

def test_fractional_relevance_scores_are_preserved_and_bounded():
    from pydantic import ValidationError
    from careeros.evaluation import evaluate
    from careeros.models import RelevanceLabels
    labels=RelevanceLabels(relevance={"a":2.7,"b":1.5})
    assert labels.relevance == {"a":2.7,"b":1.5}
    assert evaluate(["a","b"],labels.relevance,k=2)["ndcg_at_k"] == 1.0
    try:
        RelevanceLabels(relevance={"a":3.1})
    except ValidationError:
        pass
    else:
        raise AssertionError("scores above three must fail validation")

def test_resume_upload_keeps_extracted_source_unverified():
    with TestClient(app) as c:
        response=c.post('/api/profile/resume',files={'file':('resume.txt',b'Triasha Sarkar\nPython and scientific machine learning project experience.','text/plain')})
    assert response.status_code==200
    assert response.json()['evidence']['verified'] is False
    assert response.json()['characters_extracted'] > 40

def test_resume_upload_rejects_file_extension_content_mismatch():
    with TestClient(app) as c:
        response=c.post('/api/profile/resume',files={'file':('resume.pdf',b'This is not a PDF file but has enough sample text.','application/pdf')})
    assert response.status_code==422

def test_resume_upload_rejects_invalid_docx_package():
    with TestClient(app) as c:
        response=c.post('/api/profile/resume',files={'file':('resume.docx',b'not a zip package','application/vnd.openxmlformats-officedocument.wordprocessingml.document')})
    assert response.status_code==422

def test_request_body_limit_rejects_large_json_before_parsing():
    with TestClient(app) as c:
        response=c.post('/api/jobs',content=b'x'*(1024*1024+1),headers={'content-type':'application/json'})
    assert response.status_code==413

def test_resume_export_formats():
    payload={'title':'Applied ML Engineer','company':'Example','description':'Python, PyTorch, simulation and model evaluation experience.'}
    with TestClient(app) as c:
        pdf=c.post('/api/resume/export/pdf',json=payload)
        docx=c.post('/api/resume/export/docx',json=payload)
    assert pdf.status_code==200 and pdf.content.startswith(b'%PDF')
    assert docx.status_code==200 and docx.content.startswith(b'PK')

def test_board_sync_updates_existing_listing_without_duplicate_or_losing_application(tmp_path):
    from careeros.models import Application, JobInput
    s=Store(str(tmp_path/'board.db'))
    first=JobInput(title='ML Engineer',company='Example',description='Original job description with enough detail.',url='https://example.com/jobs/1',source='greenhouse')
    s.sync_board('greenhouse','example',[(first,'greenhouse:example:1')])
    saved=s.jobs()[0]
    s.add_application(Application(id='app-1',job_id=saved.id))
    updated=JobInput(title='Senior ML Engineer',company='Example',description='Updated job description with more detail.',url='https://example.com/jobs/1',source='greenhouse')
    duplicate=JobInput(title='Senior ML Engineer',company='Example',description='Updated job description with more detail.',url='https://example.com/jobs/1',source='greenhouse')
    s.sync_board('greenhouse','example',[(updated,'greenhouse:example:1'),(duplicate,'greenhouse:example:1')])
    jobs=s.jobs()
    assert len(jobs)==1
    assert jobs[0].id==saved.id
    assert jobs[0].title=='Senior ML Engineer'
    assert jobs[0].is_open is True
    assert len(jobs[0].source_history) == 1
    assert jobs[0].source_history[0].source == "greenhouse"
    assert s.applications()[0].job_id==saved.id

def test_board_sync_closes_missing_roles_only_after_successful_snapshot(tmp_path, monkeypatch):
    import asyncio
    from careeros import discovery
    from careeros.models import JobInput
    s=Store(str(tmp_path/'board.db'))
    job=JobInput(title='ML Engineer',company='Example',description='A sufficiently detailed role description.',source='greenhouse')
    s.sync_board('greenhouse','example',[(job,'greenhouse:example:1')])
    monkeypatch.setattr(discovery,'configured_boards',lambda:{'greenhouse':['example'],'lever':[],'ashby':[]})
    async def failed(_board):
        raise RuntimeError('temporary board failure')
    monkeypatch.setattr(discovery,'greenhouse',failed)
    report=asyncio.run(discovery.refresh(s))
    assert report['errors'] and s.jobs()[0].is_open is True
    monkeypatch.setattr(discovery,'greenhouse',lambda _board: asyncio.sleep(0,result=[]))
    report=asyncio.run(discovery.refresh(s))
    assert not report['errors'] and s.jobs()[0].is_open is False
    assert s.jobs()[0].source_history[0].is_open is False


def test_role_family_metrics_use_only_labeled_roles():
    from careeros.evaluation import evaluate_by_role_family

    result = evaluate_by_role_family(
        ["a", "b", "c"],
        {"a": 3, "b": 0, "c": 2},
        {"a": "ML", "b": "ML", "c": "Simulation"},
        k=2,
    )
    assert result["ML"]["labelled_jobs"] == 2
    assert result["ML"]["precision_at_k"] == 0.5
    assert result["Simulation"]["labelled_jobs"] == 1
    try:
        evaluate_by_role_family(["a"], {"a": 2}, {"unknown": "ML"}, k=1)
    except ValueError as exc:
        assert "relevance labels" in str(exc)
    else:
        raise AssertionError("unknown role-family labels must fail")


def test_application_workflow_keeps_unverified_claims_in_review(tmp_path):
    from careeros.models import Achievement, JobInput
    from careeros.orchestrator import run_application_workflow

    store = Store(str(tmp_path / "workflow.db"))
    store.put(
        "achievements",
        "Achievement",
        Achievement(
            id="workflow-achievement",
            statement="Built a Python model for engineering data.",
            skills=["Python", "machine learning"],
            evidence_ids=[],
            verified=False,
        ),
    )
    result = run_application_workflow(
        store,
        JobInput(
            title="Scientific ML Engineer",
            company="Example",
            description="Python and machine learning experience for engineering models is required.",
        ),
    )
    assert result["resume"]["experience"]
    assert result["claim_checks"][0]["supported"] is False
    assert result["claim_checks"][0]["review_required"] is True
    assert result["trace"][-1]["status"] == "needs_review"
