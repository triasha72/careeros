# Private deployment and data recovery

This setup runs CareerOS as a private, single-user service on a machine you control. It starts the FastAPI service and Streamlit dashboard from one Docker image. SQLite data is kept in a named Docker volume. The ports bind to localhost, so they are not directly reachable from other machines.

This is a local private single-user deployment, not a public multi-user service. The shared API token is a basic app-to-API access gate. If moving it to a remote host for one-person use, add a private access layer, HTTPS, origin protection, host-managed secrets, encrypted off-host backup, and monitoring first. Individual CareerOS accounts and per-user data isolation are deferred until multi-user access is needed. Follow the [private hosting plan](private-hosting-plan.md).

## Start the app

Install Docker Desktop or Docker Engine with the Compose plugin. In the repository root:

1. Copy the sample environment file and replace the token with a unique secret.

   ```bash
   cp .env.example .env
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```

   Put the generated value in `.env` as `CAREEROS_API_TOKEN`. Do not commit `.env`.

2. Build and start both services.

   ```bash
   docker compose up --build -d
   ```

3. Open the dashboard at http://127.0.0.1:8501. The API health check is at http://127.0.0.1:18000/health. API documentation is at http://127.0.0.1:18000/docs.

The host API port is 18000 to avoid a common conflict with services already using port 8000. Inside the Compose network, the dashboard reaches the API at `http://careeros:8000`. Both services use the same token. The API remains the only process that writes to the SQLite database.

## Check service health and logs

```bash
docker compose ps
docker compose logs --tail=100 careeros dashboard
```

Both containers have health checks. If a service is unhealthy, inspect its logs before restarting it:

```bash
docker compose restart careeros dashboard
```

The API rejects request bodies over 1 MiB by default. Resume uploads are limited to 8 MiB, with a small allowance for multipart headers. It checks the PDF signature, DOCX package structure and expansion size, and UTF-8 text encoding before parsing. Keep a request-size limit at any reverse proxy too. The application does not intentionally log request bodies; review the proxy and hosting provider's logging settings before handling private data there.

To stop the services without deleting data:

```bash
docker compose down
```

Do not run `docker compose down -v` unless you intend to delete the database volume.

## Back up data

Make backups while the API is stopped so the SQLite file is not changing during the copy. The backup below creates a dated archive in the current directory:

```bash
docker compose stop careeros dashboard
docker run --rm \
  -v careeros_careeros-data:/data:ro \
  -v "$PWD:/backup" \
  alpine sh -c 'tar -czf /backup/careeros-data-$(date -u +%Y%m%dT%H%M%SZ).tar.gz -C /data .'
docker compose start careeros dashboard
```

Compose may prefix the volume with the project name. Check the actual name with `docker volume ls` and replace `careeros_careeros-data` if needed. Store a copy somewhere separate from the machine running CareerOS. The archive contains personal data; protect it and limit access.

The procedure was checked on 2026-12-23 using synthetic data in a separate Docker volume. The temporary archive was written to `/private/tmp/careeros-stage1-smoke-20261223.tar.gz`, restored into a newly created volume, and removed after the records were verified. This temporary path is only a test location and is not suitable for routine backups.

For real data, run the command from a private backup folder outside the repository and database volume, preferably on encrypted storage separate from the app host. A simple starting routine is one backup each day and keeping the 30 most recent archives. This repository does not schedule backups or delete old archives; choose a durable destination and adjust retention to your storage and recovery needs before relying on it.

CareerOS also offers `GET /api/backup`, which exports records as JSON. With production mode enabled, send the token in the `X-CareerOS-Token` header. This is useful for inspecting or moving records, but the Docker volume archive is the complete SQLite backup.

### Encrypted off-host backups

For the VPS deployment, `scripts/backup-encrypted.sh` creates a consistent SQLite snapshot while the API remains online, compresses and encrypts it to an `age` public recipient, uploads it with `rclone`, verifies the remote object, and prunes the local staging folder. It requires `AGE_RECIPIENT`, `CAREEROS_BACKUP_DIR`, `CAREEROS_BACKUP_REMOTE`, `CAREEROS_BACKUP_HEARTBEAT_URL`, and `CAREEROS_APP_ENV_FILE`. Configure the private R2 bucket and host-owned rclone configuration first. The systemd backup timer is in `deploy/systemd/`. The [VPS deployment guide](vps-deployment.md) covers account and bucket setup, secret-file permissions, timer installation, alert verification, and restore checks. Keep the `age` private key outside both the VPS and backup bucket.

To check an archive, decrypt it with the age private key into a protected temporary directory, decompress the SQLite file, and run `sqlite3 <file> 'PRAGMA integrity_check;'`. For restore, stop both services, keep a copy of the current data, decrypt and decompress the chosen snapshot, then place the database at `/app/data/careeros.db` in the volume before starting CareerOS. Confirm `PRAGMA integrity_check` returns `ok`, check the health endpoints, and inspect representative records before deleting the previous volume copy.

## Export and delete personal data

Export the current records with `GET /api/backup`. In production mode, include the access token in `X-CareerOS-Token`. Keep the exported file private; it contains profile, resume evidence, application, research, and outreach records.

To remove all records from the active SQLite database, call the endpoint below with the exact confirmation text:

```bash
curl -X POST http://127.0.0.1:18000/api/privacy/delete-data \
  -H "X-CareerOS-Token: $CAREEROS_API_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"confirmation":"DELETE ALL CAREEROS DATA"}'
```

This resets the profile and removes evidence, experiences, achievements, jobs, applications, outreach, company research, and suppression entries from the active database. Export first if you may need the records. This does not delete older JSON exports, Docker volume archives, or resume files downloaded by the browser; remove those separately. There is no automatic retention deletion.

The browser dashboard keeps a manually entered token in session storage for the current tab; closing that tab clears it. Streamlit still uses the server-configured token to call the API. Neither is an individual account system. The selected VPS plan adds a Tailscale-only access boundary for one trusted user. Individual CareerOS accounts and user-level data separation remain a later multi-user stage.

## Restore a volume backup

Stop both services, extract the archive into the named volume, then start again:

```bash
docker compose down
docker run --rm \
  -v careeros_careeros-data:/data \
  -v "$PWD:/backup:ro" \
  alpine sh -c 'tar -xzf /backup/careeros-data-YYYYMMDDTHHMMSSZ.tar.gz -C /data'
docker compose up -d
```

Replace the archive name with the backup you want. Confirm the API health check and inspect a few records in the dashboard. Keep the original archive until the restored data has been checked.

## Update CareerOS

Pull the repository changes, rebuild, and restart:

```bash
git pull
docker compose up --build -d
docker compose ps
```

Keep a backup before upgrades. The application currently uses SQLite and does not provide a managed database migration or backup service.

## Optional board discovery

Set `CAREEROS_GREENHOUSE_BOARDS`, `CAREEROS_LEVER_BOARDS`, or `CAREEROS_ASHBY_BOARDS` in `.env` to comma-separated public board names. The API container runs the daily refresh while it is running. Set the timezone and daily time through `CAREEROS_TIMEZONE`, `CAREEROS_DAILY_HOUR`, and `CAREEROS_DAILY_MINUTE`. CareerOS records first-seen, last-seen, and closed timestamps; a board that fails to refresh does not close its saved listings. `CAREEROS_RESEARCH_MAX_AGE_DAYS` controls when saved company research becomes stale (90 days by default). Do not use private credentials for public board feeds.

## Before making the service public

A public multi-user deployment needs individual user accounts and authorization, HTTPS enforced by a trusted reverse proxy, rate limits, secure secret management, a managed database or carefully operated persistent storage, automated off-host backups with restore drills, and logs/alerts that avoid leaking resume or application data. A private remote single-user deployment has a smaller access scope, but still needs the remote-access and recovery controls in the [private hosting plan](private-hosting-plan.md). This repository's shared token and SQLite volume do not provide those controls by themselves.
