# Private hosting plan

## Decision for the first hosted version

CareerOS will start as a private, single-user service. Only Triasha should be able to sign in. The app will not have account creation, shared workspaces, or multi-user data access in this phase. Account creation is a later product stage.

The selected first hosted path is one Linux VPS, Tailscale Serve, one API instance, and SQLite on persistent disk. The dashboard is reachable only from devices in Triasha's tailnet. Keep the existing local Docker Compose setup as the working fallback. Do not point a public DNS record at the app or enable Tailscale Funnel.

Use a private Cloudflare R2 bucket for `age`-encrypted backups and Better Stack Heartbeat monitors for health and backup alerts. The implementation uses `rclone` for upload and an R2 lifecycle rule for 30-day retention. Keep the bucket's public development URL disabled. Account signup and remote configuration still have to be completed by the owner.

## Hosting choices

| Choice | Good fit | Main trade-off |
| --- | --- | --- |
| Keep it on a personal computer and connect through a private network such as Tailscale | Lowest exposure and no public website. Good while the computer is usually on. | The computer must stay online, and remote access depends on the private-network client. |
| A small VPS joined to Tailscale | Private remote access with no public app route. Keeps the current Compose model and SQLite. | You manage operating-system updates, Docker, disk space, and recovery. |
| Managed container host behind Cloudflare Access and a Cloudflare Tunnel | Easier host maintenance and browser access from anywhere. Access can allow just one identity. | More setup. The app origin must only accept traffic from the tunnel or validate the Access token. A public host URL by itself is not private. |

The VPS plus Tailscale path is selected for the first remote deployment. It avoids an app route on the public internet and does not require a custom domain. If browser access without a private-network client is needed later, use a managed container host with Cloudflare Access and a tunnel. Do not use a managed host's public app URL without an origin guard.

## Accounts and ownership

Create accounts only in Triasha's name and enable MFA on each one.

1. Hosting provider account, with a billing limit or usage notifications.
2. Tailscale account with only Triasha's personal devices in the tailnet.
3. Cloudflare account for a private R2 bucket and a bucket-scoped object read/write token. Keep public bucket access disabled.
4. Better Stack account with separate health and backup heartbeat monitors, notifying an email or phone Triasha checks.

Use a separate password-manager entry and a unique credential for every service. Do not reuse the app API token as a host, tunnel, storage, or monitoring credential.

## Managed-host request path

For browser access through Cloudflare, the intended path is:

```text
Browser -> Cloudflare Access login -> Cloudflare Tunnel -> private app service
```

Create the Access application first. Its allow policy should name only Triasha's verified identity. Then create the tunnel and route the protected hostname to the dashboard. Keep the API service on the host's internal network. The dashboard should call the API internally as it does in Compose.

The service must not also be reachable through an unprotected provider hostname. Disable that hostname if supported. Otherwise, enforce Cloudflare Access JWT validation at the app or restrict the origin so only the tunnel can reach it. Test both the protected hostname and the provider hostname from a signed-out browser.

Do not put `/api/backup`, export, deletion, or other data routes on an Access bypass list. If an external uptime monitor needs a health URL, expose only a minimal health response and confirm it contains no personal or system-sensitive data.

## Secrets

For the selected VPS, use root-owned environment files outside the repository with restrictive permissions. In either case:

- Set `CAREEROS_ENV=production` and a newly generated, long `CAREEROS_API_TOKEN`.
- Keep `.env`, private keys, tunnel tokens, storage credentials, and backup decryption keys out of Git and container images.
- Restrict the host API to internal networking. Do not place the API token in a public web page or URL.
- Store the `age` backup private key separately from the encrypted backup bucket and separately from the app host.
- Rotate the API, tunnel, and storage credentials if they appear in logs, shell history, a ticket, or a commit.

The current app token is a single shared service credential. Cloudflare Access can limit the first version to one person, but it does not create separate CareerOS user accounts or isolate user data. Keep that distinction clear in the UI and deployment documentation.

## Database and backups

Keep SQLite on persistent storage attached to exactly one API instance. Do not scale the API to multiple instances or put SQLite on an ephemeral filesystem. Before using real resume or application data remotely:

1. Configure a daily encrypted backup to private storage outside the host.
2. Keep the backup decryption key outside both the app host and backup bucket.
3. Set a retention period and alert on a missed backup.
4. Restore one backup to a clean volume and verify `PRAGMA integrity_check` returns `ok`.
5. Record how much data loss and recovery time the restore drill demonstrates.

Provider disk snapshots are helpful for recovery but are not the only backup. Keep an encrypted copy in an independent destination.

## Alerts

Start with one external uptime monitor for the minimal health route and one backup heartbeat that reports successful completion. Send failures to an email or push notification that Triasha actually checks. Add a disk-capacity alert from the host dashboard. Avoid sending resume text, job notes, tokens, or database contents to monitoring services.

Verify alerts by intentionally stopping a test service and by skipping a test backup. Restore the service and backup schedule after confirming the notifications.

## Later move to multiple users

Do not treat the single-user shared-token mode as multi-user-ready. Before inviting another person, implement:

- individual sign-in and session management in CareerOS;
- an authenticated user ID on every profile, evidence, resume, job, application, and research record;
- database queries and exports scoped to the signed-in user;
- tests proving one account cannot read, edit, export, or delete another account's records;
- account recovery, invitation or registration rules, and user deletion;
- a database migration from the single-user records to an explicit owner ID.

Cloudflare Access may remain as an outer access layer, but it does not replace these application controls. PostgreSQL should be considered before allowing multiple accounts or running more than one API instance.

## Go-live checklist

- [x] Select one Linux VPS, Tailscale Serve, single API instance, and SQLite for the first hosted version.
- [ ] Create the VPS, Tailscale, Cloudflare R2, and Better Stack accounts and enable MFA.
- [ ] Confirm the chosen host can persist the SQLite database for one API instance.
- [ ] Configure private access and verify the unprotected origin is unreachable.
- [ ] Add production secrets outside Git and confirm logs do not include them.
- [ ] Configure encrypted off-host backup, retention, and missed-backup alert.
- [ ] Run a restore drill using synthetic data, then document the measured recovery result.
- [ ] Configure uptime, disk, and backup alerts.
- [ ] Verify upload limits, export, and deletion through the protected route.
- [ ] Only then copy real personal records to the remote service.

## Current hosting status

Oracle Cloud Free Tier A1 launch attempts in Monterrey returned an AD-1 capacity error, so no VPS is provisioned. Private access, host secrets, encrypted off-host backup, alerting, and restore checks remain unconfigured. The app must stay local until those steps are completed.
