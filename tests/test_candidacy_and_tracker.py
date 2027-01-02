from datetime import date, datetime, timezone, timedelta
import shutil

from fastapi.testclient import TestClient

from careeros import api as api_module
from careeros.models import (
    Achievement,
    Application,
    ApplicationStageEvent,
    ApplicationStatus,
    CompanyResearchNote,
    Evidence,
    EvidenceType,
    Job,
    JobInput,
    ResearchCategory,
)
from careeros.store import Store
from careeros.services import save_job


def make_store(tmp_path, monkeypatch):
    store = Store(str(tmp_path / "career.db"))
    monkeypatch.setattr(api_module, "store", store)
    return store


def test_application_update_keeps_stage_history_interview_dates_and_follow_up(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    job = save_job(
        store,
        JobInput(
            title="Machine Learning Engineer",
            company="Example",
            description="Python and production machine learning systems are required.",
        ),
    )
    app = Application(
        id="application-1",
        job_id=job.id,
        status=ApplicationStatus.SAVED,
        stage_history=[ApplicationStageEvent(status=ApplicationStatus.SAVED)],
    )
    store.add_application(app)
    interview_at = datetime(2026, 12, 29, 15, 30, tzinfo=timezone.utc).isoformat()

    with TestClient(api_module.app) as client:
        response = client.patch(
            f"/api/applications/{app.id}",
            json={
                "status": "technical_interview",
                "notes": "Technical round with the engineering team.",
                "follow_up_date": "2026-12-30",
                "interview_events": [
                    {
                        "id": "event-1",
                        "stage": "technical_interview",
                        "scheduled_at": interview_at,
                        "notes": "Video call",
                    }
                ],
            },
        )

    assert response.status_code == 200
    updated = response.json()
    assert updated["status"] == "technical_interview"
    assert updated["follow_up_date"] == "2026-12-30"
    assert [event["status"] for event in updated["stage_history"]] == [
        "saved",
        "technical_interview",
    ]
    assert updated["interview_events"][0]["id"] == "event-1"
    assert store.get("applications", Application, app.id).notes == "Technical round with the engineering team."


def test_candidacy_review_stays_incomplete_without_source_coverage(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    request = {
        "job": {
            "title": "Scientific ML Engineer",
            "company": "Example",
            "url": "https://example.com/jobs/scientific-ml",
            "description": "Python and scientific machine learning experience required.",
        },
        "hard_gates": [
            {
                "requirement": "Python experience",
                "status": "met",
                "evidence_note": "Shown in a verified project.",
            }
        ],
    }

    with TestClient(api_module.app) as client:
        response = client.post("/api/candidacy/review", json=request)

    assert response.status_code == 200
    result = response.json()
    assert result["decision"] == "review_incomplete"
    assert set(result["missing_research_categories"]) == {
        "role_requirements",
        "company_context",
        "employee_feedback",
        "similar_profiles",
        "eligibility",
    }


def test_candidacy_review_can_recommend_apply_only_with_sources_gates_and_verified_evidence(
    tmp_path, monkeypatch
):
    store = make_store(tmp_path, monkeypatch)
    source = Evidence(
        id="source-1",
        title="Candidate-confirmed project report",
        kind=EvidenceType.PROJECT_REPORT,
        url="https://example.com/project",
        excerpt="Project report with Python model evaluation work.",
        verified=True,
    )
    store.put("evidence", "Evidence", source)
    store.put(
        "achievements",
        "Achievement",
        Achievement(
            id="achievement-1",
            statement="Built and evaluated Python machine-learning models for engineering data.",
            skills=["Python", "machine learning"],
            evidence_ids=[source.id],
            verified=True,
        ),
    )
    for category in ResearchCategory:
        store.put(
            "company_research",
            "CompanyResearchNote",
            CompanyResearchNote(
                id=f"research-{category.value}",
                company="Example",
                role="Scientific ML Engineer",
                topic=f"Checked {category.value}",
                findings="Reviewed source facts and recorded the limits of this evidence.",
                source_url=f"https://example.com/{category.value}",
                category=category,
                checked_at=date(2026, 12, 23),
            ),
        )
    request = {
        "job": {
            "title": "Scientific ML Engineer",
            "company": "Example",
            "url": "https://example.com/jobs/scientific-ml",
            "description": "Python and scientific machine learning experience required.",
        },
        "hard_gates": [
            {
                "requirement": "Python experience",
                "status": "met",
                "evidence_note": "Verified project report.",
            }
        ],
    }

    with TestClient(api_module.app) as client:
        response = client.post("/api/candidacy/review", json=request)

    assert response.status_code == 200
    result = response.json()
    assert result["decision"] == "apply"
    assert result["missing_research_categories"] == []
    assert result["verified_matched_achievements"] >= 1


def test_candidacy_review_does_not_prioritize_an_unmet_required_gate(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    request = {
        "job": {
            "title": "Scientific ML Engineer",
            "company": "Example",
            "url": "https://example.com/jobs/scientific-ml",
            "description": "Python and scientific machine learning experience required.",
        },
        "hard_gates": [
            {
                "requirement": "Required license",
                "status": "not_met",
                "evidence_note": "Candidate does not hold the required license.",
            }
        ],
    }

    with TestClient(api_module.app) as client:
        response = client.post("/api/candidacy/review", json=request)

    assert response.status_code == 200
    assert response.json()["decision"] == "do_not_prioritize"


def test_streamlit_research_helpers():
    from careeros.streamlit_app import parse_gates, role_research_links

    gates = parse_gates("Python experience | met | Verified in a project")
    assert gates[0]["status"] == "met"
    links = role_research_links("Example", "ML Engineer")
    assert {"Reddit", "Indeed", "Glassdoor", "Similar public profiles"} <= set(links)
    assert all(url.startswith("https://www.google.com/search?q=") for url in links.values())


def test_application_and_research_data_survive_restart_and_backup_restore(tmp_path):
    db_path = tmp_path / "career.db"
    store = Store(str(db_path))
    job = save_job(
        store,
        JobInput(
            title="Scientific ML Engineer",
            company="Example",
            description="Python and scientific machine learning experience required.",
        ),
    )
    application = Application(
        id="persisted-application",
        job_id=job.id,
        status=ApplicationStatus.TECHNICAL_INTERVIEW,
        notes="Interview scheduled",
    )
    store.add_application(application)
    store.put(
        "company_research",
        "CompanyResearchNote",
        CompanyResearchNote(
            id="persisted-research",
            company="Example",
            topic="Role scope",
            findings="The role focuses on scientific machine learning.",
            source_url="https://example.com/role",
            category=ResearchCategory.ROLE_REQUIREMENTS,
            checked_at=date(2026, 12, 23),
        ),
    )

    restarted = Store(str(db_path))
    assert restarted.applications()[0].notes == "Interview scheduled"
    assert restarted.research_notes()[0].topic == "Role scope"

    backup_path = tmp_path / "backup.db"
    shutil.copy2(db_path, backup_path)
    restored = Store(str(backup_path))
    assert restored.applications()[0].id == "persisted-application"
    assert restored.research_notes()[0].id == "persisted-research"


def test_personal_data_deletion_requires_exact_confirmation(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    profile = store.profile()
    profile.name = "Temporary test profile"
    store.save_profile(profile)
    job = save_job(
        store,
        JobInput(
            title="Temporary role",
            company="Example",
            description="Temporary role for checking the confirmed personal data deletion flow.",
        ),
    )
    store.add_application(Application(id="delete-app", job_id=job.id, notes="Temporary note"))
    store.put(
        "company_research",
        "CompanyResearchNote",
        CompanyResearchNote(
            id="delete-research",
            company="Example",
            topic="Temporary research",
            findings="Temporary source notes for testing personal data removal.",
            source_url="https://example.com/delete-check",
        ),
    )

    with TestClient(api_module.app) as client:
        rejected = client.post("/api/privacy/delete-data", json={"confirmation": "delete"})
        assert rejected.status_code == 422
        assert len(store.applications()) == 1

        deleted = client.post(
            "/api/privacy/delete-data",
            json={"confirmation": "DELETE ALL CAREEROS DATA"},
        )

    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True
    assert store.profile().name == "CareerOS Candidate"
    assert store.jobs() == []
    assert store.applications() == []
    assert store.research_notes() == []



def test_job_url_tracking_parameters_deduplicate_but_keep_source_history(tmp_path):
    store = Store(str(tmp_path / "source-history.db"))
    first = JobInput(
        title="ML Engineer",
        company="Example",
        description="Python model deployment and evaluation are required.",
        url="https://example.com/jobs/42?utm_source=linkedin",
        source="manual",
    )
    saved = save_job(store, first)
    second = JobInput(
        title="ML Engineer",
        company="Example",
        description="Python model deployment and evaluation are required.",
        url="http://example.com/jobs/42/?utm_medium=feed",
        source="greenhouse",
    )
    duplicate = save_job(store, second)

    assert duplicate.id == saved.id
    assert len(store.jobs()) == 1
    assert {record.source for record in duplicate.source_history} == {"manual", "greenhouse"}
    assert all(record.is_open for record in duplicate.source_history)


def test_ranking_api_returns_metrics_for_explicit_role_families(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first = save_job(store, JobInput(
        title="Scientific ML Engineer",
        company="Example",
        description="Python and scientific machine learning for engineering models.",
    ))
    second = save_job(store, JobInput(
        title="Forward Deployed Engineer",
        company="Example",
        description="Python pipelines and customer delivery for deployed systems.",
    ))

    with TestClient(api_module.app) as client:
        response = client.post(
            "/api/evaluation/ranking",
            json={
                "relevance": {first.id: 3, second.id: 1},
                "role_families": {
                    first.id: "Scientific ML",
                    second.id: "Forward deployed engineering",
                },
                "k": 2,
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["role_family_labels"] == 2
    assert body["results"]["keyword"]["by_role_family"]["Scientific ML"]["labelled_jobs"] == 1
    assert body["results"]["keyword"]["by_role_family"]["Forward deployed engineering"]["labelled_jobs"] == 1


def test_check_application_finds_previously_applied_company_role(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    saved = save_job(
        store,
        JobInput(
            title="ML Engineer",
            company="Example, LLC",
            location="San Francisco, CA",
            description="Build and evaluate machine learning models in Python.",
            url="https://example.com/careers/role-42",
        ),
    )
    store.add_application(
        Application(
            id="applied-role",
            job_id=saved.id,
            status=ApplicationStatus.APPLIED_NO_RESPONSE,
        )
    )
    candidate = {
        "title": "ML-Engineer",
        "company": "Example LLC",
        "location": "San Francisco CA",
        "description": "Build and evaluate machine learning models in Python.",
        "url": "https://jobs.example.com/opening/role-42",
    }

    with TestClient(api_module.app) as client:
        response = client.post("/api/jobs/check-application", json=candidate)

    assert response.status_code == 200
    result = response.json()
    assert result["already_applied"] is True
    assert result["matches"][0]["job_id"] == saved.id
    assert result["matches"][0]["status"] == "applied_no_response"


def test_check_application_does_not_match_same_role_in_different_known_location(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    saved = save_job(
        store,
        JobInput(
            title="ML Engineer",
            company="Example",
            location="San Francisco",
            description="Build and evaluate machine learning models in Python.",
        ),
    )
    store.add_application(Application(id="different-city", job_id=saved.id, status=ApplicationStatus.APPLIED))
    candidate = {
        "title": "ML Engineer",
        "company": "Example",
        "location": "New York",
        "description": "Build and evaluate machine learning models in Python.",
    }

    with TestClient(api_module.app) as client:
        response = client.post("/api/jobs/check-application", json=candidate)

    assert response.status_code == 200
    assert response.json()["matches"] == []


def test_expiry_closes_only_unapplied_old_jobs_and_preserves_application_history(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    now = datetime(2027, 1, 5, 12, tzinfo=timezone.utc)
    old = now - timedelta(days=31)

    def add_job(job_id, title):
        return store.add_job(
            Job(
                id=job_id,
                title=title,
                company="Example",
                location="Remote",
                description="Build production machine learning systems using Python.",
                url=f"https://example.com/jobs/{job_id}",
                source="company_career_site",
                created_at=old,
            )
        )

    untracked = add_job("old-untracked", "Untracked role")
    saved = add_job("old-saved", "Saved role")
    applied = add_job("old-applied", "Applied role")
    recent = add_job("recent", "Recent role")
    recent.created_at = now - timedelta(days=10)
    store.put("jobs", Job, recent)
    store.add_application(Application(id="saved-app", job_id=saved.id, status=ApplicationStatus.SAVED))
    applied_app = Application(
        id="applied-app",
        job_id=applied.id,
        status=ApplicationStatus.APPLIED,
        notes="Recruiter confirmed receipt.",
        stage_history=[
            ApplicationStageEvent(status=ApplicationStatus.SAVED),
            ApplicationStageEvent(status=ApplicationStatus.APPLIED),
        ],
    )
    store.add_application(applied_app)
    saved_snapshot = store.get("applications", Application, applied_app.id)

    assert store.expire_unapplied_jobs(now=now) == 2
    jobs = {job.id: job for job in store.jobs()}
    assert jobs[untracked.id].is_open is False
    assert jobs[saved.id].is_open is False
    assert jobs[applied.id].is_open is True
    assert jobs[recent.id].is_open is True
    assert jobs[untracked.id].closed_at == now
    assert store.get("applications", Application, "saved-app").status == ApplicationStatus.SAVED
    kept_application = store.get("applications", Application, applied_app.id)
    assert kept_application.model_dump() == saved_snapshot.model_dump()
    assert jobs[untracked.id].source_history[0].is_open is False
    assert jobs[untracked.id].source_history[0].closed_at == now


def test_reopened_expired_posting_gets_fresh_retention_window(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    now = datetime(2027, 1, 5, 12, tzinfo=timezone.utc)
    old = now - timedelta(days=31)
    job = store.add_job(
        Job(
            id="reposted",
            title="ML Engineer",
            company="Example",
            description="Build production machine learning systems using Python.",
            url="https://example.com/jobs/reposted",
            source="company_career_site",
            created_at=old,
        ),
        now=now,
    )
    assert store.expire_unapplied_jobs(now=now) == 1
    assert store.get("jobs", Job, job.id).is_open is False

    reopened = store.add_job(
        Job(
            id="new-feed-id",
            title="ML Engineer",
            company="Example",
            description="Build production machine learning systems using Python.",
            url="https://example.com/jobs/reposted",
            source="company_career_site",
        ),
        now=now + timedelta(days=1),
    )
    assert reopened.id == job.id
    assert reopened.is_open is True
    assert reopened.created_at > old
    assert store.expire_unapplied_jobs(now=now + timedelta(days=30)) == 0
    assert store.get("jobs", Job, job.id).is_open is True
