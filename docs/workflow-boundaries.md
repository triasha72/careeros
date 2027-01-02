# Workflow boundaries

CareerOS currently uses a fixed, deterministic sequence for application preparation. The LangGraph workflow loads saved candidate records, gathers source-linked company notes already in the database, scores role-to-evidence overlap, drafts a resume outline from saved achievements, and checks each selected claim against saved evidence.

## Allowed behavior

- Read the job description and the candidate's saved records for the requested workflow.
- Reorder or select saved achievements for review.
- Return matching terms, source IDs, verification state, score limitations, and a step trace.
- Mark a claim as needing review when a source is missing or unverified.

## Behavior that requires a separate explicit feature and review

- Browsing or collecting arbitrary career pages, review websites, or private user content.
- Sending email, submitting a job application, or changing an application status without user action.
- Creating new candidate facts, inventing evidence, or marking a claim verified based on text similarity.
- Giving an apply recommendation as an estimate of interview odds.

The workflow is not a group of autonomous AI agents today. Application preparation uses deterministic TF-IDF matching and makes no hosted model calls. A separate semantic matching option can load a local model when it is installed and selected. If other model-backed steps are added, each should have a named input and output, a recorded source trail, a clear failure path, and a candidate review step. Model output must not be allowed to set verification state or submit external actions.
