# CareerOS operations runbook

Use this for the private Compose installation and the planned VPS setup. Keep a recent encrypted off-host backup before upgrades or recovery work. Never remove the data volume as a troubleshooting step.

## Check service health

```bash
docker compose ps
curl --fail http://127.0.0.1:18000/health
curl --fail http://127.0.0.1:8501/_stcore/health
```

If either service is unhealthy, collect recent logs without sharing candidate content publicly:

```bash
docker compose logs --tail=100 careeros dashboard
```

Restart services after noting the error:

```bash
docker compose restart careeros dashboard
docker compose ps
```

## Failed upgrade

1. Keep the failed version's logs and note the deployed commit.
2. Stop the services and preserve the current data volume; do not run `docker compose down -v`.
3. Check out the last known working commit, rebuild, and start the services.
4. If startup reports a database or migration issue, do not repeatedly retry against the only database copy. Make an offline copy and follow the restore steps in [deployment.md](deployment.md).
5. Confirm both health endpoints and inspect representative records before resuming normal use.

## Lost or damaged database volume

1. Stop the services and preserve the damaged volume for diagnosis.
2. Select the newest encrypted backup from storage outside the app host.
3. Decrypt with the separately stored age private key and decompress into a protected temporary location.
4. Run `PRAGMA integrity_check` on the recovered SQLite database; continue only if it returns `ok`.
5. Restore into a new or empty volume and start the app against it.
6. Check both health endpoints, compare record counts, and inspect profile, applications, research notes, and source records.
7. Keep the original encrypted backup and damaged volume until the restored app is confirmed.

## Alerting and recovery target

Compose health checks and automatic container restart are configured. The VPS setup includes systemd health-heartbeat and encrypted-backup timers. The health check reports only after the API, dashboard, and disk-threshold checks pass. The backup heartbeat is sent only after upload verification. Configure the two monitor URLs in root-owned environment files and confirm their alert delivery before adding real data. Repeated application-error alerts are not included because logs may contain sensitive information and need a separate redaction review. Record recovery time and recovery point after a restore drill; do not claim targets before measuring them.

For VPS timer failures, inspect only the status and redacted error details:

```bash
sudo systemctl status careeros-health-heartbeat.service careeros-backup.service
sudo journalctl -u careeros-health-heartbeat.service -u careeros-backup.service --since today
```

Do not paste environment files, heartbeat URLs, resume text, or full request logs into tickets or public issue reports.
