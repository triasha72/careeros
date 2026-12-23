# Role readiness plan

This plan compares one tailored résumé with current role requirements. It is a planning aid, not an assessment of hiring outcomes. Keep the full candidate record separate from a job-specific résumé.

## Target order

1. **McKinsey — Specialist, Physical AI**: closest technical match. The résumé shows aerospace training, simulation, scientific ML, surrogate modeling, statistical analysis, and sponsor-facing work.
2. **Neural Concept — Forward Deployed Engineer, East Coast**: close match for engineering, ML, Python, and simulation, with strong value in customer communication.
3. **PhysicsX — Forward Deployed Software Engineer**: relevant applied engineering work. Make production application delivery and user evidence concrete.
4. **PhysicsX — Senior Machine Learning Engineer**: strong subject overlap, but the posting asks for at least three years of commercial, non-research work after a master's or PhD, plus scaled production systems. The résumé does not establish that post-degree tenure.
5. **McKinsey — Senior Data Scientist, Scientific AI**: methods overlap (DOE, surrogate models, graph neural networks), but the opening is in Life Sciences and asks for senior experience. Aerospace evidence alone does not establish the domain match.
6. **PhysicsX — Senior Research Machine Learning Engineer**: relevant scientific ML, but the posting emphasizes distributed multi-GPU training and GPU kernel optimization that are not shown in the résumé.

## Evidence already present in the résumé

Use these as first proof points after checking each figure and date against the original project records:

- **Scientific ML reliability:** reviewed 15,120 simulation cases; found 45% silent failures; reported a leakage-safe classifier at 96.8% accuracy and 0.986 ROC AUC on unseen geometries; traced failures to a solver convergence loop.
- **Engineering surrogate work:** built a surrogate around the Argonne GREET lifecycle model for an SAF technoeconomic study and delivered a workflow and dashboard to a sponsor.
- **Mesh and graph learning:** compared MLP, MeshGraphNet, and a point neural operator on AirfRANS with simulation-based splits and reported interpolation and out-of-distribution evaluations.
- **Industrial data work:** Rolls-Royce engine sensor data, anomaly detection, predictive maintenance, ingestion and data quality, and collaboration with lifecycle and systems engineers.
- **Communication:** engineering comparisons and sponsor-facing deliverables.

These are résumé claims, not independently verified by CareerOS. Link each to a project report, code, paper, or user-confirmed source before generating application materials. Do not treat a listed skill as proof of a deployed system.

## What exists and what remains

The public [AIRFAANS repository](https://github.com/triasha72/AIRFAANS) already has a FastAPI endpoint, Docker support, a health check, input validation, a checkpoint predictor boundary, and a deterministic analytic fixture for CI. This is a useful software demonstration. The fixture is not CFD evidence, and the repository documentation says no production deployment is claimed.

The next technical step is therefore **not to build a second API**. It is to make the existing checkpoint path easy to reproduce with a real trained checkpoint and to save measurements from an actual run.

### 1. Record a real-checkpoint service run

**Why:** PhysicsX and Neural Concept describe putting engineering models into customer workflows; McKinsey Physical AI describes deployable tools.

**Work:** use one existing AIRFAANS checkpoint with its matching dataset and release manifest. Follow the repository's release/readiness checks and configure the existing service. Save the exact commands, commit, checkpoint hash, manifest version, device, dependency versions, input case, output schema, cold-start time, repeated-request latency, and memory use. Include the /health response and one successful /v1/predict response.

**Boundary:** label the result as a local portfolio demonstration unless an actual external user or production environment has used it. If the required checkpoint/data/manifest are not portable or cannot be shared, document the access constraint and keep a small analytic fixture clearly labeled as a software test.

### 2. Make mesh/graph results easy to audit

**Why:** PhysicsX calls out point-cloud and mesh data; reviewers need to judge whether comparisons were fair.

**Work:** add a short report that points to the existing data version, split construction, normalization, seeds, metrics, hardware, failed runs, and limitations. Add one command for an affordable reproduction subset and machine-readable results if these are not already present. Keep the full expensive run optional.

**Evidence to capture:** split IDs or hashes, configs, per-seed metrics, run time, resource use, and a results table generated from saved outputs. Preserve the known shifted-coverage limitation.

### 3. Get feedback on a user-facing demo

**Why:** Neural Concept and PhysicsX Field Engineering roles involve understanding an engineer's workflow, building a useful proof of concept, and explaining trade-offs.

**Work:** package the existing engineering demo around one clear user question: intended user, inputs, outputs, assumptions, and what decision the output can inform. Ask an engineering peer or mentor to review it. Record the feedback and what changed.

**Boundary:** do not call a peer review a customer deployment or claim customer training unless it happened.

### 4. Resolve role eligibility before investing heavily

- Check location, travel, sponsorship, and export-control wording on each live posting.
- PhysicsX postings may require authorization to access controlled technology; the employer must determine eligibility. Do not infer eligibility from nationality or résumé details.
- The PhysicsX Senior MLE's post-degree experience threshold is a role-level concern. Prioritize FDE and other non-senior openings where the qualifications fit.
- McKinsey's Scientific AI Senior Data Scientist posting focuses on Life Sciences. Apply only if other evidence establishes that domain experience or if a recruiter confirms transferable engineering experience is in scope.

## Application packet work

Keep a separate résumé version and source list for each target:

- **Physical AI:** lead with simulation reliability, CFD/surrogate work, AirfRANS mesh learning, and sponsor deliverables. Add HPC only if there is a real run and record to cite.
- **Neural Concept FDE:** lead with engineering + ML, Python, simulation, Rolls-Royce collaboration, and sponsor communication. Add customer proofs of concept or training only if actually completed.
- **PhysicsX FDE:** lead with engineering workflows and reproducible software. Link the existing API/Docker demo; add real-checkpoint run measurements after capturing them.
- **PhysicsX MLE:** emphasize mesh/graph models and time-series ML, but address seniority and production evidence honestly.
- **Scientific AI:** foreground DOE, surrogate methods, uncertainty, statistical validation, and graph learning; do not imply biological or molecular experience without evidence.

## Suggested sequence

1. Confirm résumé metrics, dates, hardware, and split details against original records.
2. Run the existing AIRFAANS checkpoint-backed API using its matching checkpoint, data, and release manifest. Record the run and resource measurements.
3. Add or link the concise audit report and small-run reproduction.
4. Get one engineering peer review of the demo and record the changes.
5. Update the role-specific résumé versions with links to the resulting evidence.
6. Recheck live job pages and eligibility details before applying.

## Role sources checked

- [McKinsey Specialist — Physical AI](https://www.mckinsey.com/careers/search-jobs/jobs/specialist-physicalai-108666)
- [Neural Concept — Forward Deployed Engineer, East Coast](https://jobs.ashbyhq.com/neuralconcept/3f4532cf-dfb1-4e43-9d30-f2193e7db6e7/)
- [PhysicsX — Forward Deployed Software Engineer](https://job-boards.greenhouse.io/physicsx/jobs/4932720101)
- [PhysicsX — Senior Machine Learning Engineer](https://job-boards.greenhouse.io/physicsx/jobs/4678291101)
- [PhysicsX — Senior Research Machine Learning Engineer](https://job-boards.greenhouse.io/physicsx/jobs/4789202101)
- [McKinsey — Senior Data Scientist, Scientific AI](https://www.mckinsey.com/careers/search-jobs/jobs/seniordatascientist-scientificai-106244)

Job listings change. Recheck the employer's page before acting.


## Public source check — 23 December 2026

I checked the public portfolio and linked repositories against the résumé. These sources corroborate that the claims are represented consistently in public materials; this is not an independent rerun of the experiments or an audit of original employer/research records.

| Résumé claim | Public source check |
|---|---|
| 15,120 simulation cases; 45% candidate failures; 96.8% accuracy; 0.986 ROC AUC on unseen geometries | The [portfolio case study](https://triasha72.github.io/Portfolio/case-srm.html) lists 15,120 cases, 6,804 candidate failures (45%), and the same accuracy/AUC. |
| AIRFAANS comparison on 200 full-mesh interpolation tests across three matched seeds and three architectures | The [AIRFAANS portfolio case](https://triasha72.github.io/Portfolio/case-airfaans.html) reports the same setup and metric summary. The [repository README](https://github.com/triasha72/AIRFAANS) documents the experiment, evidence bundles, and limits. |
| Surrogate modeling, grouped physical-design splits, and R² 0.8145 | The [Surrogate Model Learning README](https://github.com/triasha72/Surrogate-model-learning/blob/main/READMe.md) reports the UCI Airfoil Self-Noise grouped holdout result, R² 0.8145, plus split sensitivity and uncertainty limitations. Do not conflate this project with the separate GREET/SAF research claim. |
| Atlanta mobility prototype scope | The [repository README](https://github.com/triasha72/atlanta-mobility-resilience-digital-twin) describes a reproducible road-network resilience prototype and explicitly says it is not a calibrated traffic assignment model. |

The public materials reviewed here do **not** independently substantiate the GREET/SAF sponsor deliverable, the estimated 5% Rolls-Royce cost reduction, or the detailed employment dates. Keep those claims if they are verified against your own records, as you confirmed, and retain suitable private or permissioned source evidence for applications. Do not publish confidential employer or sponsor material to make a résumé claim easier to verify.

