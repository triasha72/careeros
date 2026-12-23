# CareerOS roadmap

This roadmap separates work that runs on a private laptop from work required before hosting real personal data on a public server. A feature is complete only when its acceptance checks pass.

## Shipped

- [x] FastAPI service and browser dashboard.
- [x] Streamlit candidacy review, dated research notes, and application tracker backed by the API.
- [x] Source-backed candidacy output that reports missing research instead of pretending to know.
- [x] CI runs the Python test suite on pushes and pull requests.
- [x] Docker Compose starts the API and Streamlit dashboard with SQLite on a persistent volume.
- [x] Docker ports bind to localhost by default; Compose publishes the API on port 18000 and the dashboard on port 8501.
- [x] Private single-user startup, health check, backup, restore, and update instructions in [deployment.md](deployment.md).

## Stage 1: Make a dependable private installation

- [ ] Start from a clean clone using the documented Docker command.
- [ ] Confirm both Compose health checks pass and the dashboard can read and update an application through the API.
- [ ] Restart the containers and confirm saved applications and source notes remain present.
- [ ] Make a backup, restore it into a clean volume, and confirm the restored records.
- [ ] Document the tested backup file location and retention routine for the machine owner.
- [ ] Add a CI check that validates Compose configuration and imports the Streamlit app.

**Done when:** a new install, restart, and restore have each been completed successfully from the guide without manual code edits.

## Stage 2: Protect personal information before remote hosting

- [ ] Replace the shared token with individual sign-in and per-user data access.
- [ ] Put the app behind HTTPS and a maintained reverse proxy or identity-aware access layer.
- [ ] Keep secrets in the host's secret manager; rotate them without putting them in source control or logs.
- [ ] Define export, deletion, and retention behavior for resumes, application notes, and source records.
- [ ] Set request limits and ensure error logs do not include resume text, tokens, or application notes.
- [ ] Review file upload size and content handling at the deployed boundary.

**Done when:** a user can only see their own records, all remote traffic uses HTTPS, and documented export/deletion requests work.

## Stage 3: Add recovery and operational checks

- [ ] Schedule encrypted backups to storage outside the app host.
- [ ] Set a retention policy and test restore from an off-host backup.
- [ ] Add alerts for API/dashboard health failures, disk capacity, backup failures, and repeated application errors.
- [ ] Pin and regularly update dependencies; add automated dependency and container image vulnerability checks.
- [ ] Document an operator response for service failure, bad upgrade, and lost database volume.

**Done when:** an off-host backup can be restored within a documented recovery target and alerts reach the operator.

## Stage 4: Support multiple users or higher availability only if needed

- [ ] Decide whether multiple users or concurrent writes justify leaving SQLite.
- [ ] If needed, add a PostgreSQL store behind a storage interface and a tested migration from SQLite.
- [ ] Add tenant ownership to every record and enforce it in API queries.
- [ ] Add automated database backups and migration rollback/recovery steps.
- [ ] Load-test expected user and data volume before selecting production capacity.

**Done when:** the migration preserves all records, tenant isolation is tested, and expected load has measured headroom. Do not take this stage on just to make a personal local app more complicated.

## Stage 5: Improve career workflow quality

- [ ] Add a first-run checklist with profile setup, evidence review, and a sample role.
- [ ] Make source notes easier to attach to the exact requirement they support.
- [ ] Add exportable application history and follow-up reminders.
- [ ] Improve resume layout options while retaining claim-to-evidence links.
- [ ] Review the candidacy decision rules against a varied set of manually assessed roles and record false positives and false negatives.

**Done when:** first-time setup is understandable without developer help, and assessment changes are supported by reviewed examples rather than a higher score alone.

## Current release boundary

CareerOS is suitable for local, single-user experimentation. The Docker setup is not a public multi-user service. It does not yet provide individual accounts, managed database hosting, off-host automated backups, or operational alerting. Research-site content is entered and reviewed by the user; CareerOS does not automatically inspect Reddit, Glassdoor, Indeed, or LinkedIn.
