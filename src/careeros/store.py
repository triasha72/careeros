import json, os, sqlite3, uuid
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from pathlib import Path
from datetime import datetime, timezone, timedelta
from .models import *


_TRACKING_QUERY_KEYS = {"fbclid", "gclid", "mc_cid", "mc_eid", "gh_src", "ref", "trk"}

def normalize_job_url(value: str | None) -> str:
    """Normalize a public posting URL for duplicate checks while preserving role IDs."""
    raw = (value or "").strip()
    if not raw:
        return ""
    try:
        parts = urlsplit(raw)
        host = (parts.hostname or "").lower()
        if not host:
            return raw.rstrip("/")
        port = parts.port
        netloc = host if port in (None, 80, 443) else f"{host}:{port}"
        query = urlencode(
            [(key, item)
            for key, item in parse_qsl(parts.query, keep_blank_values=True)
            if key.lower() not in _TRACKING_QUERY_KEYS and not key.lower().startswith("utm_")]
        )
        path = parts.path.rstrip("/") or "/"
        return urlunsplit(("https", netloc, path, query, ""))
    except ValueError:
        return raw.rstrip("/")

def uid() -> str: return str(uuid.uuid4())

def dump(model): return model.model_dump_json()
def load(model, value): return model.model_validate_json(value)

class Store:
    def __init__(self, path: str | None = None):
        self.path = path or os.getenv("CAREEROS_DB", "data/careeros.db")
        if self.path != ":memory:": Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.init()
    def connect(self):
        db=sqlite3.connect(self.path); db.row_factory=sqlite3.Row; db.execute("PRAGMA foreign_keys=ON"); return db
    def init(self):
        with self.connect() as d:
            d.executescript('''CREATE TABLE IF NOT EXISTS profile (id INTEGER PRIMARY KEY CHECK(id=1), data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS evidence (id TEXT PRIMARY KEY, data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS experiences (id TEXT PRIMARY KEY, data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS achievements (id TEXT PRIMARY KEY, data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, external_id TEXT UNIQUE, data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS applications (id TEXT PRIMARY KEY, job_id TEXT NOT NULL UNIQUE REFERENCES jobs(id) ON DELETE CASCADE, data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS outreach (id TEXT PRIMARY KEY, data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS suppression (email TEXT PRIMARY KEY, reason TEXT NOT NULL, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS company_research (id TEXT PRIMARY KEY, data TEXT NOT NULL);''')
            if not d.execute("SELECT 1 FROM profile WHERE id=1").fetchone(): d.execute("INSERT INTO profile VALUES(1,?)",(dump(CandidateProfile()),))
    def profile(self):
        with self.connect() as d: return load(CandidateProfile,d.execute("SELECT data FROM profile WHERE id=1").fetchone()[0])
    def save_profile(self, p):
        p.updated_at=datetime.now(timezone.utc)
        with self.connect() as d: d.execute("UPDATE profile SET data=? WHERE id=1",(dump(p),))
        return p
    def put(self, table, model, value):
        with self.connect() as d: d.execute(f"INSERT INTO {table}(id,data) VALUES(?,?) ON CONFLICT(id) DO UPDATE SET data=excluded.data",(value.id,dump(value)))
        return value
    def get_all(self, table, model):
        with self.connect() as d: rows=d.execute(f"SELECT data FROM {table}").fetchall()
        return [load(model,r[0]) for r in rows]
    def get(self, table, model, id):
        with self.connect() as d: row=d.execute(f"SELECT data FROM {table} WHERE id=?",(id,)).fetchone()
        return load(model,row[0]) if row else None

    def record_job_source(self, job, source, url, external_id=None, is_open=True, now=None):
        now = now or datetime.now(timezone.utc)
        normalized_url = normalize_job_url(url)
        current = next((item for item in job.source_history if item.source == source and item.external_id == external_id and normalize_job_url(item.url) == normalized_url), None)
        if current:
            current.last_seen_at = now
            current.is_open = is_open
            current.closed_at = None if is_open else (current.closed_at or now)
            current.url = url or current.url
            return current
        if external_id:
            for item in job.source_history:
                if item.source == source and item.external_id == external_id and item.is_open:
                    item.is_open = False
                    item.closed_at = now
        item = JobSourceRecord(source=source or "manual", url=url or "", external_id=external_id, first_seen_at=now, last_seen_at=now, is_open=is_open, closed_at=None if is_open else now)
        job.source_history.append(item)
        return item

    def add_job(self, job, now=None):
        now = now or datetime.now(timezone.utc)
        existing=self.jobs()
        for saved in existing:
            same_external=bool(job.external_id and saved.external_id==job.external_id)
            same_url=bool(job.url and saved.url and normalize_job_url(saved.url)==normalize_job_url(job.url))
            same_manual=bool(not job.url and not saved.url and (saved.title.casefold(),saved.company.casefold(),saved.location.casefold())==(job.title.casefold(),job.company.casefold(),job.location.casefold()))
            if same_external or same_url or same_manual:
                was_closed = not saved.is_open
                if same_external:
                    job.id=saved.id
                    job.created_at=now if was_closed else saved.created_at
                    job.source_history=saved.source_history
                    saved=job
                elif was_closed:
                    saved.created_at=now
                saved.last_seen_at=now; saved.is_open=True; saved.closed_at=None
                self.record_job_source(saved,job.source,job.url,job.external_id,now=now)
                with self.connect() as d: d.execute("UPDATE jobs SET data=? WHERE id=?",(dump(saved),saved.id))
                return saved
        job.last_seen_at=now
        self.record_job_source(job,job.source,job.url,job.external_id,now=now)
        with self.connect() as d: d.execute("INSERT INTO jobs VALUES(?,?,?)",(job.id,job.external_id,dump(job)))
        return job
    def sync_board(self, source, board, jobs):
        """Save a complete public board snapshot and mark missing listings closed."""
        prefix=f"{source}:{board}:"; seen=set(); saved=0
        for job,external_id in jobs:
            with self.connect() as d:
                row=d.execute("SELECT id,data FROM jobs WHERE external_id=?",(external_id,)).fetchone()
            if row:
                record=load(Job,row["data"])
                was_closed = not record.is_open
                record.title=job.title; record.company=job.company; record.description=job.description
                record.location=job.location; record.url=job.url; record.source=job.source
                record.posted_at=job.posted_at; record.last_seen_at=datetime.now(timezone.utc)
                if was_closed:
                    record.created_at=record.last_seen_at
                record.is_open=True; record.closed_at=None
                self.record_job_source(record,job.source,job.url,external_id)
                with self.connect() as d: d.execute("UPDATE jobs SET data=? WHERE id=?",(dump(record),record.id))
            else:
                record=Job(id=uid(),external_id=external_id,last_seen_at=datetime.now(timezone.utc),**job.model_dump())
                self.record_job_source(record,job.source,job.url,external_id)
                with self.connect() as d: d.execute("INSERT INTO jobs VALUES(?,?,?)",(record.id,record.external_id,dump(record)))
            if record.external_id.startswith(prefix): seen.add(record.external_id)
            saved+=1
        now=datetime.now(timezone.utc)
        with self.connect() as d:
            records=[row for row in d.execute("SELECT id,data,external_id FROM jobs WHERE external_id IS NOT NULL").fetchall() if row["external_id"].startswith(prefix)]
            for row in records:
                if row["external_id"] in seen: continue
                record=load(Job,row["data"])
                if record.is_open:
                    record.is_open=False; record.closed_at=now
                    for source_record in record.source_history:
                        if source_record.external_id == row["external_id"]:
                            source_record.is_open=False; source_record.closed_at=now
                    d.execute("UPDATE jobs SET data=? WHERE id=?",(dump(record),row["id"]))
        return saved
    def expire_unapplied_jobs(self, now=None):
        """Close postings after 30 days while retaining job and application records."""
        now = now or datetime.now(timezone.utc)
        cutoff = now - timedelta(days=30)
        expired = 0
        with self.connect() as d:
            rows = d.execute(
                "SELECT jobs.id, jobs.data FROM jobs "
                "LEFT JOIN applications ON applications.job_id = jobs.id"
            ).fetchall()
            for row in rows:
                job = load(Job, row["data"])
                if not job.is_open or job.created_at > cutoff:
                    continue
                application_row = d.execute(
                    "SELECT data FROM applications WHERE job_id = ?", (row["id"],)
                ).fetchone()
                if application_row and load(Application, application_row["data"]).status != ApplicationStatus.SAVED:
                    continue
                job.is_open = False
                job.closed_at = now
                for source_record in job.source_history:
                    if source_record.is_open:
                        source_record.is_open = False
                        source_record.closed_at = now
                d.execute("UPDATE jobs SET data = ? WHERE id = ?", (dump(job), row["id"]))
                expired += 1
        return expired

    def jobs(self): return self.get_all("jobs",Job)
    def add_application(self,a):
        with self.connect() as d: d.execute("INSERT INTO applications VALUES(?,?,?) ON CONFLICT(job_id) DO UPDATE SET data=excluded.data",(a.id,a.job_id,dump(a)))
        return a
    def applications(self): return self.get_all("applications",Application)
    def add_outreach(self,o): return self.put("outreach",OutreachDraft,o)
    def outreach(self): return self.get_all("outreach",OutreachDraft)
    def research_notes(self): return self.get_all("company_research",CompanyResearchNote)
    def suppress(self,email,reason="user request"):
        with self.connect() as d: d.execute("INSERT OR REPLACE INTO suppression VALUES(?,?,?)",(email.lower(),reason,datetime.now(timezone.utc).isoformat()))
    def is_suppressed(self,email):
        with self.connect() as d: return bool(d.execute("SELECT 1 FROM suppression WHERE email=?",(email.lower(),)).fetchone())
    def clear_personal_data(self):
        tables=("applications","outreach","company_research","achievements","experiences","evidence","jobs","suppression")
        counts={}
        with self.connect() as d:
            d.execute("PRAGMA secure_delete=ON")
            for table in tables:
                counts[table]=d.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                d.execute(f"DELETE FROM {table}")
            counts["profile"]=1
            d.execute("UPDATE profile SET data=? WHERE id=1",(dump(CandidateProfile()),))
        with self.connect() as d:
            d.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            d.execute("VACUUM")
        return counts
    def seed(self):
        if self.get_all("achievements",Achievement): return
        ev=[Evidence(id=uid(),title="Candidate supplied project context",excerpt="Initial values are examples inferred from the project brief. Review and verify before using in an application.")]
        self.put("evidence","Evidence",ev[0])
        examples=[
          ("NURBS-BEM surrogate modelling","Built surrogate modelling workflows for electromagnetic simulation using numerical methods and PyTorch.",["Python","PyTorch","surrogate modelling","numerical methods","simulation"],["NURBS-BEM"]),
          ("AirfRANS research","Explored graph and point-based neural methods for fluid simulation datasets.",["Python","PyTorch","scientific machine learning","CFD","graph neural networks"],["AirfRANS"]),
          ("Aerospace engineering","Applied engineering analysis and simulation in an aerospace industry setting.",["aerospace","simulation","engineering analysis"],["ALTEN","Rolls-Royce"]),
          ("Surrogate model research","Compared machine learning approaches for accelerating engineering analysis.",["machine learning","surrogate modelling","model evaluation"],["SMAC"])]
        for title,statement,skills,metrics in examples:
            exp=Experience(id=uid(),title=title,organization="Candidate project (review details)",kind=ExperienceType.PROJECT,description="Seeded from the supplied brief; confirm dates, role, results and evidence.",skills=skills)
            ach=Achievement(id=uid(),experience_id=exp.id,statement=statement,skills=skills,metrics=metrics,evidence_ids=[ev[0].id],verified=False)
            exp.achievement_ids=[ach.id]; self.put("experiences","Experience",exp); self.put("achievements","Achievement",ach)
        return self.profile()
