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
2. **Job tracking:** follow saved roles through applications, HR calls, interviews, offers, and rejections with notes and follow-up dates. Un-applied postings are marked closed after 30 days, with their tracker records retained.
3. **Job discovery:** collect public Greenhouse and Lever listings and schedule refreshes while the API is running.
4. **Career development:** compare saved role descriptions with recorded skills and surface possible gaps.

The daily workflow is only partly automated today. CareerOS does not search LinkedIn or review sites, send email, or claim that a saved role is newly posted unless a source provides that information.

## Milestone status

| Milestone | Current status |
| --- | --- |
| M1: Candidate knowledge | Shipped: profile, experience, achievement, and evidence records in SQLite |
| M2: Retrieval | Shipped keyword, TF-IDF, and hybrid baselines; semantic retrieval is optional |
| M3: Job analysis | Shipped: first-pass evidence score, strengths, and gaps |
| M4: Agent workflows | Partial: controlled deterministic LangGraph workflow; no LLM agents yet |
| M5: Resume engineering | Shipped baseline PDF/DOCX generation with source-linked claims; human review remains required |
| M6: Job discovery | Partial: Greenhouse, Lever, and Ashby public feeds, plus market-specific search links and manual company career-site intake |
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

- [ ] Configure private single-user access and allow only Triasha's verified identity or tailnet devices.
- [ ] Keep the VPS origin off the public internet and expose the dashboard through Tailscale Serve.
- [ ] Keep secrets in the host's secret manager and ensure they do not appear in source control or logs.
- [x] Define export and deletion behavior for active records; document that backups and downloaded files need separate retention.
- [x] Set API request body limits. Review API server and reverse-proxy log settings before remote use.
- [x] Review resume size and content handling, including file signatures and DOCX expansion bounds.

**Progress:** export and deletion controls, request limits, and resume checks are implemented. The first hosted version is private and single-user, so individual accounts and user isolation are deferred to Stage 7. Oracle Free Tier A1 launch attempts in Monterrey returned an AD-1 capacity error, so no VPS is provisioned. Private access, host secrets, backup setup, and restore checks remain open. See the [private hosting plan](private-hosting-plan.md).

## Stage 3: Strengthen the role-to-application workflow

- [x] Treat company research older than the configured freshness window as stale; default is 90 days.
- [x] Return source IDs, URLs, source types, check dates, and freshness in candidacy review results.
- [x] Return source details and review status for each tailored achievement claim.
- [x] Show claim/source review details in the browser dashboard and ask for human confirmation before resume export.
- [x] Keep user-reviewed company and team notes with source URL, date checked, category, and findings; link to permitted public research pages.
- [x] Add interview practice prompts tied to matched achievements and missing evidence, without inventing candidate answers.
- [x] Show which skills and achievements a role-specific draft selects or leaves out, and require a human review before use.

**Progress:** source freshness, claim provenance, selection comparison, and evidence-led interview practice are implemented. CareerOS still does not automatically browse research sites or rewrite achievement claims.

## Stage 4: Measure matching quality

- [x] Add a hybrid keyword and TF-IDF option alongside the existing ranking methods.
- [x] Add a blank reviewed-label template and describe how to build a varied evaluation set without publishing personal data.
- [x] Return label distribution and sample size with Precision@K, Recall@K, and NDCG@K.\n- [x] Accept decimal relevance ratings from 0 through 3 and preserve graded scores in NDCG.
- [ ] Review and label at least 30 varied roles using the method in [matching-evaluation.md](matching-evaluation.md).
- [ ] Record false positives and false negatives by role family, then change ranking only when the labelled results support it.

**Progress:** fifteen decimal candidate ratings have been recorded, with evidence notes still pending for all fifteen roles. One separate NVIDIA role has a candidate-provided positive label. The endpoint accepts fractional labels. Quality is not validated until a varied set of at least 30 roles is supported by reviewed evidence notes and errors are inspected.

## Stage 5: Improve public job discovery

- [x] Add the Ashby public job posting feed alongside Greenhouse and Lever.
- [x] Add market-specific public search links and manual intake for reviewed company career-site postings without crawling arbitrary sites.
- [x] Store first-seen time, last-seen time, and closed state for feed listings.
- [x] Reconcile listings after a complete successful board refresh; a failed board fetch does not close its jobs.
- [x] Add isolated regression coverage for duplicate listing IDs, updated listings, application links, and failed refreshes.
- [ ] Check duplicate and stale handling against several real public boards and preserve reviewed labels when listings update.
- [ ] Add an opt-in daily report after source coverage and ranking quality are measured.
- [x] Keep LinkedIn and review-site research to permitted integrations or user-supplied notes; do not scrape.

**Progress:** Ashby is implemented. Market search links cover several regions, and company postings can be saved with their original URL and pasted description. These links do not collect listings. Broader permitted feeds, field-quality checks, and measured daily prioritization remain open.

## Stage 6: Add recovery and maintenance checks

- [x] Add a script for consistent SQLite snapshots, gzip compression, age encryption, and retention cleanup.
- [x] Document off-host backup setup and a safe restore procedure.
- [x] Add VPS deployment instructions, loopback-only preflight, off-host upload, and systemd health/backup timer examples.
- [x] Configure automated dependency update pull requests for Python packages, the base Docker image, and GitHub Actions.
- [x] Document service failure, bad upgrade, and database volume recovery steps.
- [ ] Configure an off-host encrypted backup destination and run the first scheduled backup.
- [ ] Restore an encrypted snapshot into an isolated volume and record the restore result and recovery time.
- [ ] Add alerts for API/dashboard health failures, disk capacity, backup failures, and repeated application errors.

**Progress:** repository-side backup, upload, timer, and heartbeat tooling is present. No off-host destination or alert receiver has been configured on a VPS. Stage 6 is not complete until accounts are configured, a scheduled backup uploads successfully, and an encrypted restore drill succeeds.

## Stage 7: Support multiple users or higher availability only if needed

- [ ] Decide whether user count or concurrent writes justify leaving SQLite.
- [ ] If needed, add PostgreSQL behind a storage interface and a tested migration from SQLite.
- [ ] Add individual sign-in, tenant ownership to every record, and enforce ownership in every API query.
- [ ] Load-test expected user and data volume before selecting production capacity.

**Done when:** migration preserves records, tenant isolation is tested, and measured load has headroom. Skip this stage for a personal local app unless the need is real.

## Current release boundary

CareerOS is a private, single-user product in code. Docker Compose binds the app to localhost, checks service health, and restarts containers. The repository includes VPS instructions, encrypted backup tooling, health and backup heartbeat timers, and a recovery runbook. These files do not prove that a live host, backup destination, or alert receiver has been configured. Follow the [production-readiness checklist](production-readiness.md) and record the host-side checks before relying on the service with important data.

The app includes per-achievement matching explanations, optional role-family metrics, source-history records, data export/deletion routes, and a fixed reviewable workflow. These features still need candidate review in real use. The app is not ready for public multi-user access. It does not provide individual accounts or tenant isolation. Broader job discovery uses market-specific public search links and manually reviewed career-site postings. Automatic imports remain limited to configured public Greenhouse, Lever, and Ashby feeds. Research-site content is user-supplied and reviewed; CareerOS does not automatically inspect Reddit, Glassdoor, Indeed, or LinkedIn.


## Listing retention

Un-applied postings are marked closed once they have been saved for 30 days. The clock restarts when a closed posting is seen again and reopened. CareerOS keeps the listing, source history, and any application record. Application statuses beyond “Saved” are excluded from automatic expiry. The cleanup runs once at API startup and hourly thereafter. This limits stale active listings without erasing application history.
