# Role readiness plan

This plan compares one tailored résumé with current role requirements. It is a planning aid, not an assessment of hiring outcomes. Keep the full candidate record separate from a job-specific résumé.

## Target order

1. **McKinsey — Specialist, Physical AI**: closest technical match. The résumé already shows aerospace training, simulation, scientific ML, surrogate modeling, statistical analysis, and sponsor-facing work.
2. **Neural Concept — Forward Deployed Engineer, East Coast**: close match for engineering + ML + Python + simulation, with strong value in customer communication.
3. **PhysicsX — Forward Deployed Software Engineer**: relevant applied engineering work, but the résumé should make production application delivery and customer use more concrete.
4. **PhysicsX — Senior Machine Learning Engineer**: strong subject overlap, but the posting asks for at least three years of commercial, non-research work after a master's or PhD, plus scaled production systems. The résumé does not establish that post-degree tenure.
5. **McKinsey — Senior Data Scientist, Scientific AI**: methods overlap (DOE, surrogate models, graph neural networks), but the opening is in Life Sciences and asks for senior experience. Aerospace evidence alone does not establish the domain match.
6. **PhysicsX — Senior Research Machine Learning Engineer**: relevant scientific ML, but the posting emphasizes distributed multi-GPU training and GPU kernel optimization that are not shown in the résumé.

## Evidence already present in the résumé

Use these as the first proof points after checking every figure and date against the original project records:

- **Scientific ML reliability:** reviewed 15,120 simulation cases; found 45% silent failures; reported a leakage-safe classifier at 96.8% accuracy and 0.986 ROC AUC on unseen geometries; traced failures to a solver convergence loop.
- **Engineering surrogate work:** built a surrogate around the Argonne GREET lifecycle model for an SAF technoeconomic study and delivered a workflow and dashboard to a sponsor.
- **Mesh and graph learning:** compared MLP, MeshGraphNet, and a point neural operator on AirfRANS, with simulation-based splits and reported interpolation and out-of-distribution evaluations.
- **Industrial data work:** Rolls-Royce engine sensor data, anomaly detection, predictive maintenance, ingestion and data quality, and collaboration with lifecycle and systems engineers.
- **Communication:** engineering comparisons and sponsor-facing deliverables.

These are résumé claims, not independently verified by CareerOS. Link each to a project report, code, paper, or user-confirmed source before generating application materials. Do not convert skills listed in a résumé into proof of deployed systems.

## Gaps and concrete closure work

### 1. Show a reproducible engineering ML service

**Why:** PhysicsX and Neural Concept describe putting models into engineering workflows; McKinsey Physical AI describes deployable tools.

**Build:** choose an existing public project (preferably AirfRANS). Add a small inference service with a documented input schema, model/version metadata, input validation, a repeatable example, and a clear error response. Include a Docker run path and a lightweight CI job. Do not claim production deployment unless a real user or environment has used it.

**Evidence to capture:** repository link, clean setup from a fresh environment, sample input/output, measured latency and resource use on named hardware, automated checks, and a short screen recording or screenshots. State clearly that this is a portfolio demonstration.

### 2. Make the mesh/graph project easy to audit

**Why:** PhysicsX specifically calls out point-cloud and mesh data; reviewers need to judge whether comparisons are fair.

**Build:** publish a concise report describing data versions, split construction, normalization, seeds, metrics, hardware, failed runs, and limitations. Add one command that reproduces a small subset and machine-readable result files. Keep the full expensive run optional.

**Evidence to capture:** test split IDs or hashes, config files, per-seed metrics, run time, resource use, and a results table generated from saved outputs. Preserve the known shifted-coverage limitation; do not hide it.

### 3. Demonstrate customer-style delivery

**Why:** Neural Concept and PhysicsX Field Engineering roles involve understanding an engineer's workflow, building a useful proof of concept, and explaining trade-offs.

**Build:** package one engineering question as a small user-facing demo: problem, intended user, inputs, outputs, assumptions, and a short walkthrough. Use a real public project or an approved, de-identified example. Ask an engineering peer or mentor to review whether the output answers the stated question.

**Evidence to capture:** reviewer role (with permission), feedback, changes made, and a brief explanation of the decision the demo supports. Do not call a peer review a customer deployment or claim customer training unless it happened.

### 4. Resolve work and role eligibility before investing heavily

- Check each posting's location, travel, sponsorship, and export-control wording directly with the employer.
- PhysicsX postings may require authorization to access controlled technology; the employer must determine eligibility. Do not infer eligibility from nationality or résumé details.
- The PhysicsX Senior MLE's post-degree experience threshold is a role-level concern. Prioritize the FDE and other non-senior openings where the qualifications fit.
- McKinsey's Scientific AI Senior Data Scientist posting focuses on Life Sciences. Apply only if other, unlisted evidence establishes that domain experience or if the role's recruiter confirms transferable engineering experience is in scope.

## Application packet work

For each target, keep a separate résumé version and a source list:

- **Physical AI:** lead with simulation reliability, CFD/surrogate work, AirfRANS mesh learning, and sponsor deliverables. Add HPC only if there is a real run and record to cite.
- **Neural Concept FDE:** lead with engineering + ML, Python, simulation, Rolls-Royce collaboration, and sponsor communication. Add customer proofs of concept or training only if actually completed.
- **PhysicsX FDE:** lead with engineering workflows and reproducible software. Add API, Docker, CI, and user evidence from the new demo once completed.
- **PhysicsX MLE:** emphasize mesh/graph models and time-series ML, but address the seniority and production evidence honestly.
- **Scientific AI:** foreground DOE, surrogate methods, uncertainty, statistical validation, and graph learning; do not imply biological or molecular experience without evidence.

## Suggested sequence

1. Review the existing AirfRANS repository and confirm all résumé numbers, dates, hardware, and split details.
2. Add the reproducible inference example and run instructions.
3. Add the audit report and small-run reproduction.
4. Ask one engineering reviewer for feedback on the demo and record what changed.
5. Update the role-specific résumé versions with links to the resulting artifacts.
6. Recheck the live job pages and eligibility details before applying.

## Role sources checked

- [McKinsey Specialist — Physical AI](https://www.mckinsey.com/careers/search-jobs/jobs/specialist-physicalai-108666)
- [Neural Concept — Forward Deployed Engineer, East Coast](https://jobs.ashbyhq.com/neuralconcept/3f4532cf-dfb1-4e43-9d30-f2193e7db6e7/)
- [PhysicsX — Forward Deployed Software Engineer](https://job-boards.greenhouse.io/physicsx/jobs/4932720101)
- [PhysicsX — Senior Machine Learning Engineer](https://job-boards.greenhouse.io/physicsx/jobs/4678291101)
- [PhysicsX — Senior Research Machine Learning Engineer](https://job-boards.greenhouse.io/physicsx/jobs/4789202101)
- [McKinsey — Senior Data Scientist, Scientific AI](https://www.mckinsey.com/careers/search-jobs/jobs/seniordatascientist-scientificai-106244)

Job listings change. Recheck the employer's page before acting.
