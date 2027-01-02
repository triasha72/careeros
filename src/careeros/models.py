from datetime import date, datetime, timezone
from enum import StrEnum
from pydantic import BaseModel, Field, field_validator

class EvidenceType(StrEnum):
    RESUME = "resume"
    GITHUB = "github"
    PROJECT_REPORT = "project_report"
    RESEARCH_PAPER = "research_paper"
    USER_CONFIRMED = "user_confirmed"
    OTHER = "other"

class ExperienceType(StrEnum):
    EMPLOYMENT = "employment"
    RESEARCH = "research"
    PROJECT = "project"
    EDUCATION = "education"

class ApplicationStatus(StrEnum):
    SAVED = "saved"
    APPLIED = "applied"
    APPLIED_NO_RESPONSE = "applied_no_response"
    HR_CALL = "hr_call"
    SCREENING = "screening"
    INTERVIEW = "interview"
    TECHNICAL_INTERVIEW = "technical_interview"
    FINAL_INTERVIEW = "final_interview"
    OFFER = "offer"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"

class OutreachStatus(StrEnum):
    DRAFT = "draft"
    APPROVED = "approved"
    SENT = "sent"
    REPLIED = "replied"
    FOLLOW_UP = "follow_up"
    CLOSED = "closed"

class CandidateProfile(BaseModel):
    name: str = "CareerOS Candidate"
    headline: str = "Applied ML and Scientific ML Engineer"
    summary: str = "Aerospace engineer building machine learning and scientific computing systems."
    skills: list[str] = Field(default_factory=lambda: ["Python", "PyTorch", "machine learning", "scientific computing", "simulation", "numerical methods"])
    target_roles: list[str] = Field(default_factory=lambda: ["Applied ML Engineer", "Scientific ML Engineer"])
    locations: list[str] = Field(default_factory=list)
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Evidence(BaseModel):
    id: str
    title: str
    kind: EvidenceType = EvidenceType.USER_CONFIRMED
    url: str | None = None
    excerpt: str = ""
    verified: bool = False
    verified_by: str | None = None
    verified_at: datetime | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Achievement(BaseModel):
    id: str
    experience_id: str | None = None
    statement: str
    skills: list[str] = Field(default_factory=list)
    metrics: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    verified: bool = False
    verified_by: str | None = None
    verified_at: datetime | None = None

class Experience(BaseModel):
    id: str
    title: str
    organization: str
    kind: ExperienceType = ExperienceType.PROJECT
    start_date: date | None = None
    end_date: date | None = None
    description: str = ""
    skills: list[str] = Field(default_factory=list)
    achievement_ids: list[str] = Field(default_factory=list)

class JobInput(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    company: str = Field(min_length=1, max_length=300)
    description: str = Field(min_length=20, max_length=100_000)
    location: str = ""
    url: str = ""
    source: str = "manual"
    posted_at: date | None = None

class JobSourceRecord(BaseModel):
    source: str
    url: str = ""
    external_id: str | None = None
    first_seen_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_open: bool = True
    closed_at: datetime | None = None

class Job(JobInput):
    id: str
    external_id: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen_at: datetime | None = None
    closed_at: datetime | None = None
    is_open: bool = True
    source_history: list[JobSourceRecord] = Field(default_factory=list)

class ApplicationStageEvent(BaseModel):
    status: ApplicationStatus
    changed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    note: str = ""

class InterviewEvent(BaseModel):
    id: str
    stage: ApplicationStatus
    scheduled_at: datetime
    notes: str = ""

class Application(BaseModel):
    id: str
    job_id: str
    status: ApplicationStatus = ApplicationStatus.SAVED
    notes: str = ""
    follow_up_date: date | None = None
    stage_history: list[ApplicationStageEvent] = Field(default_factory=list)
    interview_events: list[InterviewEvent] = Field(default_factory=list)
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ApplicationUpdate(BaseModel):
    status: ApplicationStatus | None = None
    notes: str | None = Field(default=None, max_length=10_000)
    follow_up_date: date | None = None
    interview_events: list[InterviewEvent] | None = None

class OutreachDraft(BaseModel):
    id: str
    company: str
    recipient_name: str = ""
    recipient_role: str = ""
    source_url: str = ""
    why_relevant: str
    subject: str
    body: str
    status: OutreachStatus = OutreachStatus.DRAFT
    outcome: str = ""
    sent_at: datetime | None = None
    follow_up_date: date | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class EvidenceMatch(BaseModel):
    achievement_id: str
    retrieval_score: float
    matching_terms: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    verified: bool = False
    review_note: str

class JobAnalysis(BaseModel):
    job_id: str | None = None
    title: str
    company: str
    fit_score: int = Field(ge=0, le=100)
    matched_skills: list[str]
    missing_skills: list[str]
    evidence: list[Achievement]
    strengths: list[str]
    gaps: list[str]
    contribution: list[str]
    recommendation: str
    score_method: str = "Transparent weighted keyword and evidence match"
    evidence_matches: list[EvidenceMatch] = Field(default_factory=list)
    score_limitations: str = "Text overlap is a first-pass aid. It does not confirm qualification, context, or job fit."

class EvidenceReview(BaseModel):
    verified: bool

class DeletePersonalDataRequest(BaseModel):
    confirmation: str = Field(min_length=1, max_length=64)

class RelevanceLabels(BaseModel):
    relevance: dict[str, float] = Field(min_length=1)
    role_families: dict[str, str] = Field(default_factory=dict, max_length=100)
    @field_validator("relevance")
    @classmethod
    def finite_relevance(cls, value):
        from math import isfinite
        if any(not isfinite(score) or score < 0 or score > 3 for score in value.values()):
            raise ValueError("relevance scores must be finite numbers from 0 to 3")
        return value
    k: int = Field(default=5, ge=1, le=100)

class ResearchCategory(StrEnum):
    ROLE_REQUIREMENTS = "role_requirements"
    COMPANY_CONTEXT = "company_context"
    EMPLOYEE_FEEDBACK = "employee_feedback"
    SIMILAR_PROFILES = "similar_profiles"
    ELIGIBILITY = "eligibility"

class GateStatus(StrEnum):
    MET = "met"
    PARTLY_MET = "partly_met"
    NOT_MET = "not_met"
    UNKNOWN = "unknown"

class HardGateInput(BaseModel):
    requirement: str = Field(min_length=3, max_length=500)
    status: GateStatus = GateStatus.UNKNOWN
    evidence_note: str = Field(default="", max_length=2_000)

class CandidacyReviewInput(BaseModel):
    job: JobInput
    hard_gates: list[HardGateInput] = Field(default_factory=list, max_length=30)

class CompanyResearchNote(BaseModel):
    id: str
    company: str = Field(min_length=1, max_length=300)
    role: str = ""
    topic: str = Field(min_length=2, max_length=300)
    findings: str = Field(min_length=10, max_length=20_000)
    source_url: str = Field(min_length=8, max_length=2_000)
    source_kind: str = "company_site"
    category: ResearchCategory = ResearchCategory.COMPANY_CONTEXT
    checked_at: date | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class GitHubRepositoryInput(BaseModel):
    owner: str = Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9-]+$")
    repository: str = Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9_.-]+$")
