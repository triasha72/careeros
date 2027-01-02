# CareerOS

**CareerOS is a career intelligence and job search system** for reviewing a role, checking it against documented experience, preparing an honest application, and tracking the process.

The long-term direction is a multi-agent platform with specialist steps for candidate knowledge, job discovery, company research, candidacy evaluation, resume engineering, claim verification, and career development. The current product already has the core records, matching, resume workflow, source notes, tracker, and a controlled LangGraph workflow. That workflow is deterministic today; it does not run seven independent LLM agents. We are building the evidence and evaluation foundations first so future model-assisted steps can be checked and reviewed.

See the [product and technical roadmap](docs/roadmap.md) for the workflow architecture, shipped milestones, and staged plan. The [production-readiness checklist](docs/production-readiness.md) separates code already in the repository from setup that still needs to be completed on the private host. Review the [workflow boundaries](docs/workflow-boundaries.md) and [privacy notes](docs/privacy-and-data.md) before using personal records.

CareerOS is a career workspace for evidence-backed job matching, application tracking, resume tailoring and professional outreach. Its key rule is simple: generated materials can reorganize and clarify verified experience, but cannot add unsupported claims.

## What works today

- Candidate profile, experience, achievement and evidence records stored in SQLite, including public GitHub README ingestion.
- Text search and a first-pass job score with per-achievement matching terms, source IDs, and verification status. Matching terms explain retrieval and do not prove a requirement is met.
- Job analysis with strengths, gaps, contribution ideas and evidence links, plus a LangGraph-controlled four-step workflow and claim-source checks.
- PDF, DOCX and TXT resume ingestion as unverified source material.
- Tailored PDF and DOCX resume exports; all selected claims link to candidate records.
- Offline ranking metrics: Precision@K, Recall@K and NDCG@K, with optional role-family breakdowns from reviewed labels.
- Tailored resume draft generation as structured content, with each bullet linked to source evidence.
- Job intake from Greenhouse, Lever, and Ashby public board endpoints, plus market-specific search links and manual intake for company career-site postings. URL and source ID deduplication, source history with first/last-seen state, automatic 30-day expiry for un-applied listings (kept in the tracker archive), a pre-save warning for matching company/role/location records, listing open/closed tracking, scheduled discovery, and a daily digest.
- Sourced company research notes, outreach drafts and outcomes, suppression list and basic response metrics.
- Application pipeline tracker with saved, awaiting-response, HR, screening, interview-round, offer, rejection and withdrawal states, plus notes and follow-up dates. Before saving, CareerOS checks for a matching company and role and warns when an existing tracker record may already cover it.
- Candidate evidence review, achievement approval, workflow trace, skill gap summary and JSON backup.
- Browser dashboard and optional Streamlit dashboard backed by the same REST API and local SQLite store.
- Role-research links for Reddit, Indeed, Glassdoor, Blind/Fishbowl, public professional profiles, and official company materials. Research is recorded as user-reviewed, source-linked notes; the app does not claim to browse or verify those sources automatically.

Market-specific search links are shortcuts for public job searches. To use an employer career page, review the posting, then paste its URL and description into CareerOS. Arbitrary career pages are not fetched automatically. Greenhouse, Lever, and Ashby imports use their public job-board feeds when configured.

Keyword, TF-IDF, and hybrid ranking work without model keys. Optional semantic matching uses a local Sentence Transformers model after installation and downloads its model weights on first use. Model-backed workflows remain replaceable; no hosted model API is required. LinkedIn is not scraped. Public ATS boards are used where available. Compare ranking methods against manually reviewed labels using [the evaluation guide and blank template](docs/matching-evaluation.md). Use the [candidate relevance review sheet](docs/candidate-relevance-review.md) to label roles consistently. Your decimal self-ratings are recorded separately in [candidate role ratings](docs/candidate-role-ratings.md).

## Quick start

Requires Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[docs,test,streamlit]'
careeros init
uvicorn careeros.api:app --reload
```

Open http://127.0.0.1:8000. For first setup the app creates a local SQLite database at `data/careeros.db`. Change `CAREEROS_DB` to use another path. The API docs are at `/docs`. To use the Streamlit dashboard in a second terminal, run `streamlit run src/careeros/streamlit_app.py`. It connects to the API at `CAREEROS_API_URL` (default `http://127.0.0.1:8000`) and uses `CAREEROS_API_TOKEN` when the API is in production mode. Set `CAREEROS_TIMEZONE` for interview event times (default `America/New_York`).

## API examples

```bash
curl http://127.0.0.1:8000/api/profile
curl -X POST http://127.0.0.1:8000/api/jobs/analyze \
  -H 'Content-Type: application/json' \
  -d '{"title":"Applied ML Engineer","company":"Example","description":"Python, PyTorch, simulation and model evaluation"}'
```

Resume and public GitHub README upload are available in the candidate profile panel. GitHub ingestion reads only the public repository README through the official REST API; imported content stays unverified until you review it. A `GITHUB_TOKEN` environment variable can raise the API rate limit for public reads and needs only read access. For semantic matching, install `pip install -e ".[semantic]"`; model weights are downloaded on first semantic request. Resume upload is available in the candidate profile panel. Exports are available after entering a job description. PDF and DOCX parsing/export use the optional `docs` dependencies. The `careeros.evaluation` module provides ranking metrics for manually labelled relevance data.

## Candidacy review standard

CareerOS gives a first-pass evidence match, not hiring odds. See [the candidacy review standard](docs/candidacy-review-standard.md) for the required research, evidence checks, realistic apply/skip recommendation, and resume/cover-letter rules. The Streamlit Candidacy review panel opens targeted public searches for employee feedback, role profiles, and official company material. Save dated notes under the five research categories, then submit the job URL, description, and explicit hard-gate assessments to `POST /api/candidacy/review`. The endpoint reports **Apply**, **Apply as a stretch**, **Do not prioritize**, or **Review incomplete** with current source coverage and evidence. Notes older than `CAREEROS_RESEARCH_MAX_AGE_DAYS` (90 days by default) are marked stale. CareerOS does not scrape review sites or verify public profiles automatically.

## Tailored resume review and interview practice

The Streamlit **Resume and interview** tab compares which saved achievements and skills a role-specific draft selects or leaves out. It shows verification status and keeps achievement wording unchanged. The same tab creates practice prompts from matched evidence and missing requirements; it does not invent answers. Review each source and write your own response before using any draft.

The API endpoints are `POST /api/resume/compare` and `POST /api/interview/prep`; both accept the usual job JSON with title, company, description, and optional posting URL. Resume comparison is a selection view, not a visual PDF diff or a rewritten master resume.

## Application tracker

The Streamlit dashboard lets you move each saved application through Saved, Applied, Applied — waiting for a response, HR call, recruiter screening, interview, technical interview, final interview, Offer, Rejected, and Withdrawn. Each application keeps notes, a next follow-up date, a stage-change history, and scheduled HR/interview events. It uses the same FastAPI service and SQLite store as the browser dashboard. Updates use `PATCH /api/applications/{application_id}` and stage changes are retained.

## Controlled application workflow

`POST /api/workflows/application` runs five ordered LangGraph steps: candidate evidence, company notes, fit evaluation, resume drafting and claim checks. The workflow is deterministic and does not call a model provider. It pauses short of any external action; review the output before using it. Its `trace` field explains which step ran and where source material is missing.

## Project map

- `src/careeros/models.py`: data contracts
- `src/careeros/store.py`: SQLite persistence
- `src/careeros/matching.py`: transparent fit scoring and evidence retrieval
- `src/careeros/services.py`: workflows
- `src/careeros/api.py`: HTTP API and dashboard
- `src/careeros/collectors.py`: public ATS job feeds

## Role readiness

See [the role readiness plan](docs/role-readiness-plan.md) for the evidence already present in the tailored résumé, the gaps that need real work, and a staged plan for McKinsey Physical AI, Neural Concept FDE, and similar engineering ML roles. The plan does not treat résumé claims as verified sources or suggest claiming work that has not been done.

## Privacy and safety

Candidate and outreach data remain local by default. Do not add private contact data without a legitimate source. CareerOS never sends email. Drafts require a human to review and send them. This version is a personal-use foundation, not a multi-user hosted service. Before remote use, add individual authentication and per-user data isolation, HTTPS at a trusted reverse proxy, host-managed secrets, off-host encrypted backups, and operational monitoring.

## Development

```bash
pytest
```

CI runs the test suite, validates the Docker Compose file, starts the Streamlit server long enough to check its health endpoint, and builds both Docker images. Run the Compose check locally with a disposable token:

```bash
CAREEROS_API_TOKEN=ci-only-token docker compose config --quiet
```

## Ranking comparison and data review

Candidate source records can be reviewed in the profile panel. Reviews record the candidate and time. Reviewing a source does not automatically verify achievements; add and confirm those separately. Saved roles can be ranked by keyword overlap, TF-IDF, hybrid, or optional semantic similarity. To compare methods, label saved job IDs with relevance 0–3 and call `POST /api/evaluation/ranking` with `{"relevance":{"JOB_ID":3},"k":5}`. Labels and job IDs stay in your local database; the endpoint returns Precision@K, Recall@K, and NDCG@K plus sample size and label distribution for the available methods. Download a full local data backup from the job board panel or `GET /api/backup`.

For a private single-user deployment, set `CAREEROS_ENV=production` and a long random `CAREEROS_API_TOKEN`. Requests under `/api/` then require the token in `X-CareerOS-Token`; the browser dashboard keeps a manually entered token in the current tab's session storage. Streamlit uses the server-configured token. This is a shared-token gate, not individual sign-in or multi-user data isolation. See [the deployment guide](docs/deployment.md) for request and resume size limits, export, confirmed data deletion, backup, and restore instructions.

## Daily discovery

To refresh configured public boards automatically each day while the app process is running, set `CAREEROS_GREENHOUSE_BOARDS`, `CAREEROS_LEVER_BOARDS`, and/or `CAREEROS_ASHBY_BOARDS` to comma-separated public board slugs. The [Ashby public posting API](https://developers.ashbyhq.com/docs/public-job-posting-api) is used for listed jobs. The default schedule is 7:00 AM in `America/New_York`; set `CAREEROS_TIMEZONE`, `CAREEROS_DAILY_HOUR` and `CAREEROS_DAILY_MINUTE` to change it. `POST /api/discovery/refresh` refreshes immediately. Listings include first-seen, last-seen, and closed timestamps; a board fetch failure never closes listings. The daily digest is available at `GET /api/digest`. If the app is stopped, the local scheduler cannot run; production needs an always-on service or an external scheduler.

## Current limits

CareerOS is still a single-user local application. Public deployment needs managed storage and backups, HTTPS and reverse proxy hardening, a stronger authentication system, and operational monitoring. Matching can use keyword overlap, TF-IDF or optional local Sentence Transformers retrieval; its report is an aid to review, not an employment decision. Board refresh supports Greenhouse, Lever, and Ashby when configured. Research notes are user supplied; the app does not discover people or send outreach. Daily email delivery, contact discovery, and an LLM provider are not included. See [the roadmap](docs/roadmap.md) for product and reliability gaps still open.


## Private deployment

The Docker Compose setup starts both the API and Streamlit dashboard on localhost, with SQLite stored in a persistent volume. Open the dashboard at http://127.0.0.1:8501; the host API port is 18000. The private install, tracker update, container restart, and backup restore were checked with synthetic data on 2026-12-23. Follow [the private deployment and recovery guide](docs/deployment.md) for startup, health checks, backup, restore, and update steps. This setup is for one trusted user on a machine you control; it is not ready for direct public exposure or multiple users.

## Roadmap

See the [CareerOS roadmap](docs/roadmap.md) for shipped work, private-install acceptance checks, security and recovery work needed before remote hosting, and longer-term improvements. Complete Stage 1 by installing from a clean clone and verifying restart and restore. Do not expose the service publicly until Stage 2 access and HTTPS requirements are met.

For an operator response guide covering unhealthy services, failed upgrades, and data-volume recovery, see the [operations runbook](docs/operations-runbook.md). Encrypted backup setup and restore steps are in the [deployment guide](docs/deployment.md).

The first hosted version is planned as a private single-user VPS with Tailscale. See the [private hosting plan](docs/private-hosting-plan.md) and [VPS deployment guide](docs/vps-deployment.md). Multi-user accounts and per-user data separation are a later stage.

## Local Docker run

Copy `.env.example` to `.env`, replace the access token with a long random value, then run `docker compose up --build`. The container listens only on localhost port 8000 by default and stores data in a persistent Docker volume. A public GitHub token can be set in `.env` to raise the README API rate limit; only read access is needed. Keep backups outside the machine as well. Do not expose this single-user service directly to the public internet.


### Job listing retention

Un-applied postings are marked closed after 30 days from the time they are saved or reopened. CareerOS keeps the posting record and source history so the tracker remains useful. Existing application records and their stage history are preserved, and roles that have moved beyond the “Saved” stage are not expired by this rule. Cleanup runs at startup and hourly while the API is running.
