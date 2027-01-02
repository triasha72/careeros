# Privacy and candidate data

CareerOS is currently designed for private, single-person use. Treat its database, exports, logs, and backups as sensitive because they can contain resume content, work history, application status, interview notes, and company research.

## What is stored

CareerOS stores the candidate profile, experiences, achievements, evidence-source details, saved job descriptions and URLs, source history, application statuses and notes, interview events, outreach drafts, and company research notes. A JSON backup can include these records.

The app can read a public repository README when the user asks it to. Imported text remains unverified until reviewed. Job-board and company-site searches open in the user's browser. CareerOS does not fetch arbitrary employer career pages or review-site content.

## Access and logs

The private deployment uses a shared API token for dashboard-to-API access. It does not identify separate people and must not be exposed as a public multi-user login. Keep the token in a protected host file and use private network access.

Application code does not intentionally log request bodies. Hosting platforms, reverse proxies, and container tools can have their own logs. Do not share full logs, screenshots, environment files, or backups in public issues. Review access to the host and backup destination.

## Export and removal

- Export records through the authenticated JSON backup endpoint at /api/backup.
- To clear all records in the database, use the explicit deletion endpoint at /api/privacy/delete-data. It requires the exact confirmation phrase DELETE ALL CAREEROS DATA.
- Database deletion does not erase existing JSON exports, copied database files, encrypted backups, or downloaded resume files. Remove those separately according to the retention policy for the storage location.
- Before removal, keep a backup only if the candidate intends to retain the data. Test the deletion flow on disposable data first.

## Job posting retention

Un-applied job postings are marked closed after 30 days from when they are saved or reopened. Closing a posting removes it from active recommendations and marks open source records closed. It does not delete the saved job, application record, notes, interview events, or stage history. Jobs marked beyond “Saved” are excluded from automatic expiry. Cleanup runs at API startup and hourly while the API is running.

## Retention and future accounts

The private owner is responsible for deciding how long to keep applications, research, exports, and backups. The repository's backup configuration can expire uploaded files after the selected retention period, but it does not automatically delete old local exports or every copy outside the app database.

Before adding other users, replace the shared-token access pattern with individual sign-in, record ownership checks on every API route, and a verified way for each person to export and remove their own records.
