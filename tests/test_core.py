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
