# CareerOS

CareerOS is a career workspace for evidence-backed job matching, application tracking, resume tailoring and professional outreach. Its key rule is simple: generated materials can reorganize and clarify verified experience, but cannot add unsupported claims.

## What works today

- Candidate profile, experience, achievement and evidence records stored in SQLite.
- Text search and a transparent hybrid job-fit score based on matching skills and evidence.
- Job analysis with strengths, gaps, contribution ideas and evidence links.
- PDF, DOCX and TXT resume ingestion as unverified source material.
- Tailored PDF and DOCX resume exports; all selected claims link to candidate records.
- Offline ranking metrics: Precision@K, Recall@K and NDCG@K.
- Tailored resume draft generation as structured content, with each bullet linked to source evidence.
- Job intake from Greenhouse and Lever public board endpoints, deduplication and application tracking.
- Outreach drafts and outcomes, approval state, suppression list and basic response metrics.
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
