# CareerOS roadmap

## Product direction

CareerOS is being built as a career intelligence and job search system for one practical workflow: understand a role, compare it with documented experience, prepare an honest application, and track what happens next. The longer-term design uses coordinated specialist steps, with clear evidence and human review at important decisions.

The planned responsibilities are:

- **Candidate knowledge:** keep a structured record of projects, experience, achievements, and their sources.
- **Job discovery:** find dated roles from permitted company and applicant tracking system feeds, then remove duplicates.
- **Company research:** collect useful context about the company, team, role, and employee or candidate feedback.
- **Candidate evaluation:** separate direct matches, transferable experience, and gaps; explain the evidence and the risks.
- **Resume engineering:** select relevant, supported achievements and create a readable role-specific resume.
- **Verification:** check each claim against its source, preserve the meaning of metrics, and flag unsupported wording.
- **Career development:** find recurring skill gaps and turn them into practical learning or project work.

Today, these are implemented as data-backed features and controlled workflow steps, not seven independent LLM agents. The current LangGraph workflow is deterministic and does not call a model provider. Company and employee research is entered by the user. This is deliberate: prove the data, retrieval, and checks first, then add model-backed steps behind the same interfaces.

## Current workflows

1. **Role application review:** enter a job description and official posting URL, assess hard requirements, add dated source notes, review matches and gaps, then tailor supported experience.
2. **Job tracking:** follow saved roles through applications, HR calls, interviews, offers, and rejections with notes and follow-up dates.
3. **Job discovery:** collect public Greenhouse and Lever listings and schedule refreshes while the API is running.
4. **Career development:** compare saved role descriptions with recorded skills and surface possible gaps.

The daily workflow is only partly automated today. CareerOS does not search LinkedIn or review sites, send email, or claim that a saved role is newly posted unless a source provides that information.

## Milestone status

| Milestone | Current status |
| --- | --- |
| M1: Candidate knowledge | Shipped: profile, experience, achievement, and evidence records in SQLite |
| M2: Retrieval | Shipped baseline keyword and TF-IDF search; semantic retrieval is optional |
| M3: Job analysis | Shipped: first-pass evidence score, strengths, and gaps |
| M4: Agent workflows | Partial: controlled deterministic LangGraph workflow; no LLM agents yet |
| M5: Resume engineering | Shipped baseline PDF/DOCX generation with source-linked claims; human review remains required |
| M6: Job discovery | Partial: Greenhouse and Lever only; no Ashby or permitted LinkedIn integration |
| M7: Daily intelligence | Partial: scheduled board refresh and API digest; no email delivery or complete multi-source search |
| M8: Deployment | Shipped local Docker setup and CI; no public multi-user hosting or operations service |

## Shipped

- [x] FastAPI service, browser dashboard, and Streamlit dashboard.
- [x] Evidence-backed candidate records and public GitHub README import as unverified source material.
- [x] Keyword/TF-IDF matching, optional semantic matching, and offline ranking metrics.
- [x] Application workflow, source-linked resume exports, and candidacy checks that report missing research.
- [x] Greenhouse and Lever collectors, scheduled refresh, and application stage/interview tracking.
- [x] CI runs the Python test suite on pushes and pull requests.
- [x] Docker Compose runs API and dashboard with SQLite on a persistent volume; API is at host port 18000 and dashboard at 8501.
- [x] Private single-user setup, health checks, backup, restore, and update steps in [deployment.md](deployment.md).

## Stage 1: Make a dependable private installation

- [x] Start from a clean clone using the documented Docker command.
- [x] Confirm both Compose health checks pass and the dashboard can read and update an application through the API.
- [x] Restart the containers and confirm saved applications and source notes remain present.
- [x] Make a backup, restore it into a clean volume, and confirm the restored records.
- [x] Document the tested temporary backup location and a safe retention recommendation in [deployment.md](deployment.md). A permanent destination remains a per-machine setup choice.
- [x] Add CI checks for Compose configuration and Streamlit app startup.
- [x] Add an isolated regression test that reopens the SQLite store and restores a copied backup database.

**Done:** a clean install, tracker update, container restart, backup, and clean-volume restore were checked on 2026-12-23 using synthetic data in separate temporary Docker volumes. No records in the normal CareerOS volume were changed.

## Stage 2: Protect personal information before remote hosting

- [ ] Replace the shared token with individual sign-in and per-user data access.
- [ ] Put the app behind HTTPS and a maintained reverse proxy or identity-aware access layer.
- [ ] Keep secrets in the host's secret manager and ensure they do not appear in source control or logs.
- [x] Define export and deletion behavior for active records; document that backups and downloaded files need separate retention.
- [x] Set API request body limits. Review API server and reverse-proxy log settings before remote use.
- [x] Review resume size and content handling, including file signatures and DOCX expansion bounds.

**Progress:** export and deletion controls, request limits, and resume checks are implemented. Individual sign-in, user isolation, HTTPS, and host-managed secrets remain open before remote hosting.

## Stage 3: Add recovery and operational checks

- [ ] Schedule encrypted backups to storage outside the app host.
- [ ] Set a retention policy and test restore from an off-host backup.
- [ ] Add alerts for API/dashboard health failures, disk capacity, backup failures, and repeated application errors.
- [ ] Pin and regularly update dependencies; add automated dependency and container image vulnerability checks.
- [ ] Document response steps for service failure, a bad upgrade, or a lost database volume.

**Done when:** an off-host backup restores within a documented recovery target and alerts reach the operator.

## Stage 4: Expand the multi-agent and research workflow

- [ ] Add provider-neutral LLM interfaces only where current deterministic rules are insufficient.
- [ ] Add company research from permitted search or company sources, with URL, date, and quoted evidence stored for review.
- [ ] Add a verification step that can send unsupported draft claims back for correction.
- [ ] Add a human approval point before exporting or using any generated application material.
- [ ] Add interview preparation and a comparison showing what changed from the master resume.

**Done when:** each generated conclusion links to inspectable evidence, unsupported claims are blocked or flagged, and the user can review every material change.

## Stage 5: Measure matching quality as Applied ML work

- [ ] Build a small, varied set of job descriptions with manually reviewed relevance and fit labels.
- [ ] Compare keyword, TF-IDF, optional semantic, and hybrid evidence-based rankings.
- [ ] Report Precision@5, Recall@10, NDCG@10, human-rated relevance, and ranking consistency.
- [ ] Record false positives and false negatives and revise the method only when results support the change.
- [ ] Publish the dataset method, evaluation limits, and results without private candidate information.

**Done when:** the ranking has repeatable measurements against reviewed examples rather than a score with no validation.

## Stage 6: Broaden discovery and daily intelligence

- [ ] Add Ashby public job feeds and carefully selected company career sources.
- [ ] Store listing source, first-seen time, update time, location, level, and original application URL where available.
- [ ] Improve duplicate handling and identify stale or removed listings.
- [ ] Treat LinkedIn jobs and recruiter posts only through permitted alerts or integrations; do not rely on unauthorized scraping.
- [ ] Add an opt-in daily report after source coverage and ranking quality are measured.

**Done when:** each listing is traceable to a source and time, duplicates/stale roles are handled, and the report shows why roles were prioritized.

## Stage 7: Support multiple users or higher availability only if needed

- [ ] Decide whether user count or concurrent writes justify leaving SQLite.
- [ ] If needed, add PostgreSQL behind a storage interface and a tested migration from SQLite.
- [ ] Add tenant ownership to every record and enforce it in API queries.
- [ ] Add database backup and migration recovery steps.
- [ ] Load-test expected user and data volume before selecting production capacity.

**Done when:** migration preserves records, tenant isolation is tested, and measured load has headroom. Skip this stage for a personal local app unless the need is real.

## Current release boundary

CareerOS is suitable for local, single-user experimentation. Its Compose setup is not a public multi-user service. It does not yet provide individual accounts, managed database hosting, off-host automatic backups, or operational alerting. Research-site content is user-supplied and reviewed; CareerOS does not automatically inspect Reddit, Glassdoor, Indeed, or LinkedIn.
