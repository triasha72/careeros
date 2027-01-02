# Matching evaluation

CareerOS ranking is a first-pass aid. Do not call it accurate until it has been compared with a varied set of roles labelled by a person.

## Collect a small review set

Save at least 30 role postings that cover different job families, seniority levels, companies, and close/non-close matches. Use public postings or synthetic examples; do not put private resume text or contact details in a shared dataset. Keep the posting URL and the date you captured it. Give each role one overall 0–3 relevance label based on the candidate's documented evidence:

| Label | Meaning |
| --- | --- |
| 0 | Not relevant to this role |
| 1 | Weak fit or mostly indirect evidence |
| 2 | Useful transferable evidence with gaps |
| 3 | Strong fit backed by direct evidence |

Include several roles with no strong evidence. Label before looking at CareerOS's ranking when practical, and record who reviewed the labels and when.

## Evaluate methods

Save the roles in CareerOS and submit their IDs and labels to `POST /api/evaluation/ranking`:

```json
{
  "relevance": {
    "saved-job-id": 3,
    "another-saved-job-id": 1
  },
  "k": 5,
  "role_families": {
    "saved-job-id": "Scientific ML",
    "another-saved-job-id": "Forward deployed engineering"
  }
}
```

The endpoint compares keyword, TF-IDF, hybrid keyword/TF-IDF, and optional semantic ranking. It returns Precision@K, Recall@K, and NDCG@K. Scores can be any finite number from 0 through 3, including decimals. NDCG uses the full score. Precision and recall count scores above 0 as relevant. Add a role-family map to get separate metrics for explicitly labelled groups. Roles with no family label are omitted from that breakdown. For each family, K is capped at that family's labelled role count so a small group is not scored against absent result slots.

## Report limits

Keep the raw labels private unless they contain no personal data. Record the sample size, collection date, role mix, label method, model availability, and all three metrics. With fewer than 30 varied roles, describe results as an initial check, not validation. The seed set and candidate self-ratings are useful for workflow checks, not independent validation. Keep a held-out set that is not used to tune ranking weights. Do not tune and report on the same roles without calling out that limitation. Review false positives and false negatives manually before changing weights.

`evaluation-template.csv` is a blank starting sheet. `evaluation-seed.csv` contains seventeen candidate-supplied roles: three NVIDIA roles and one each from LangChain, BCG X, EY, Avathon, Sieve, GlobalFoundries, Meta, McKinsey, Helsing, Collinear.AI, Open Orion, Focused Energy, Genentech, and a second GlobalFoundries role. One NVIDIA role has a candidate-labeled positive score; fifteen roles have initial candidate ratings recorded in [candidate-role-ratings.md](candidate-role-ratings.md), and one newly added GlobalFoundries role has an assessment summary but no candidate rating. Posting references are source identifiers, not CareerOS database IDs; after saving a role in CareerOS, use the generated job ID when calling the evaluation endpoint. URL fields are blank when the candidate did not provide them. These examples are not enough to measure performance or claim validation.
