# CareerOS

CareerOS is a career workspace for evidence-backed job matching, application tracking, resume tailoring and professional outreach. Its key rule is simple: generated materials can reorganize and clarify verified experience, but cannot add unsupported claims.

## What works today

- Candidate profile, experience, achievement and evidence records stored in SQLite.
- Text search and a transparent hybrid job-fit score based on matching skills and evidence.
- Job analysis with strengths, gaps, contribution ideas and evidence links, plus a four-step workflow trace and claim-source checks.
- PDF, DOCX and TXT resume ingestion as unverified source material.
- Tailored PDF and DOCX resume exports; all selected claims link to candidate records.
- Offline ranking metrics: Precision@K, Recall@K and NDCG@K.
- Tailored resume draft generation as structured content, with each bullet linked to source evidence.
- Job intake from Greenhouse and Lever public board endpoints, URL and source ID deduplication, scheduled discovery and a daily digest.
- Sourced company research notes, outreach drafts and outcomes, suppression list and basic response metrics.
- Candidate evidence review, achievement approval, workflow trace, skill gap summary and JSON backup.
- Web dashboard and REST API. Local-first, no model key required.

The initial matching method is intentionally explainable and deterministic. A replaceable model layer, background scheduling, richer document parsing, and provider integrations can be added without tying the project to one paid service. LinkedIn is not scraped. Public ATS boards are used where available.

## Quick start

Requires Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[docs,test]'
careeros init
uvicorn careeros.api:app --reload
```

Open http://127.0.0.1:8000. For first setup the app creates a local SQLite database at `data/careeros.db`. Change `CAREEROS_DB` to use another path. The API docs are at `/docs`.

## API examples

```bash
curl http://127.0.0.1:8000/api/profile
curl -X POST http://127.0.0.1:8000/api/jobs/analyze \
  -H 'Content-Type: application/json' \
  -d '{"title":"Applied ML Engineer","company":"Example","description":"Python, PyTorch, simulation and model evaluation"}'
```

Resume upload is available in the candidate profile panel. Exports are available after entering a job description. PDF and DOCX parsing/export use the optional `docs` dependencies. The `careeros.evaluation` module provides ranking metrics for manually labelled relevance data.

## Project map

- `src/careeros/models.py`: data contracts
- `src/careeros/store.py`: SQLite persistence
- `src/careeros/matching.py`: transparent fit scoring and evidence retrieval
- `src/careeros/services.py`: workflows
- `src/careeros/api.py`: HTTP API and dashboard
- `src/careeros/collectors.py`: public ATS job feeds

## Privacy and safety

Candidate and outreach data remain local by default. Do not add private contact data without a legitimate source. CareerOS never sends email. Drafts require a human to review and send them. This version is a personal-use foundation, not a multi-user hosted service: before public deployment, add authentication, encrypted secrets, backups, retention controls and a managed database.

## Development

```bash
pytest
```

## Ranking comparison and data review

Candidate source records can be reviewed in the profile panel. Reviews record the candidate and time. Reviewing a source does not automatically verify achievements; add and confirm those separately. Saved roles can be ranked with TF-IDF. To compare the keyword and TF-IDF baselines, label saved job IDs with relevance 0–3 and call `POST /api/evaluation/ranking` with `{"relevance":{"JOB_ID":3},"k":5}`. Download a full local data backup from the job board panel or `GET /api/backup`.

For a single-user deployment behind a trusted HTTPS host, set `CAREEROS_ENV=production` and a long random `CAREEROS_API_TOKEN`. Requests under `/api/` then require the token in `X-CareerOS-Token`; the dashboard's Workspace access button stores it in that browser. This is a basic single-user gate, not multi-user authentication or a replacement for a properly secured reverse proxy.


## Daily discovery

To refresh configured public boards automatically each day while the app process is running, set `CAREEROS_GREENHOUSE_BOARDS` and/or `CAREEROS_LEVER_BOARDS` to comma-separated board slugs. The default schedule is 7:00 AM in `America/New_York`; set `CAREEROS_TIMEZONE`, `CAREEROS_DAILY_HOUR` and `CAREEROS_DAILY_MINUTE` to change it. `POST /api/discovery/refresh` refreshes immediately. The daily digest is available at `GET /api/digest`. If the app is stopped, the local scheduler cannot run; production needs an always-on service or an external scheduler.


## Current limits

CareerOS is still a single-user local application. Public deployment needs managed storage and backups, HTTPS and reverse proxy hardening, a stronger authentication system, and operational monitoring. Matching uses lexical and TF-IDF scoring rather than a semantic embedding model; its report is an aid to review, not an employment decision. Board refresh supports Greenhouse and Lever only. Research notes are user supplied; the app does not discover people or send outreach. Daily email delivery, contact discovery, polished resume templates, Ashby, and an LLM provider are not included.


## Local Docker run

Copy `.env.example` to `.env`, replace the access token with a long random value, then run `docker compose up --build`. The container listens only on localhost port 8000 by default and stores data in a persistent Docker volume. Keep backups outside the machine as well. Do not expose this single-user service directly to the public internet.
