# Private VPS deployment

This guide prepares a single-user CareerOS host on an Ubuntu Linux VPS. The app remains reachable only from devices in Triasha's Tailscale network. It does not create a public web endpoint or multi-user accounts.

## Accounts and host

Create these accounts in your own name and enable MFA:

1. A VPS provider account. Create one Ubuntu LTS server and use SSH keys. Do not choose a managed database because this stage uses one SQLite database on one API instance.
2. A Tailscale account. Add only your own computer and phone to the tailnet. Do not invite other users.
3. A Cloudflare account for a private R2 backup bucket. Create a bucket-scoped object read/write token, disable public access, and use an R2 lifecycle rule for 30-day retention.
4. A Better Stack account with separate health and daily-backup Heartbeat monitors, notifying an email or phone you check.

The VPS provider is intentionally not prescribed here. Select one based on region, support, account security, and predictable monthly cost. Start with one instance and check actual memory and disk use before resizing. Keep the provider recovery console available in case private networking is misconfigured.

## 1. Prepare the VPS

Install Docker Engine with the Compose plugin, Tailscale, `age`, `rclone`, `curl`, and `python3` using the official installation instructions for the selected Ubuntu release. Keep automatic security updates enabled. Use an SSH key for initial setup, then confirm Tailscale access before restricting public SSH at the provider firewall. Keep a provider console recovery path.

Create protected host directories and clone the repository:

```bash
sudo install -d -o root -g root -m 700 /etc/careeros
sudo install -d -o root -g root -m 700 /var/backups/careeros
sudo install -d -o root -g root -m 755 /opt/careeros
sudo chown "$USER":"$USER" /opt/careeros
git clone https://github.com/triasha72/careeros.git /opt/careeros
```

Keep the Compose ports loopback-only. The current [compose.yaml](../compose.yaml) maps API port 18000 and dashboard port 8501 to `127.0.0.1`. Do not change either binding to `0.0.0.0` for this deployment.

## 2. Put the dashboard on your private network

Sign in the VPS and your personal devices to the same Tailscale account. Enable MagicDNS and HTTPS certificates in the tailnet settings. Add a deny-by-default access policy that permits only your identity and the VPS service. Tailscale documents [Serve](https://tailscale.com/docs/features/tailscale-serve) as a private service proxy for devices in the tailnet. Do not use Tailscale Funnel, which publishes a service to the public internet.

Start the app first as described below, then configure Serve for the dashboard only:

```bash
sudo tailscale serve --bg 8501
sudo tailscale serve status
```

Keep API port 18000 off the Tailscale Serve route. The dashboard already contacts that API internally through the Compose network. The app uses the API token for server-to-server access.

## 3. Create the app secret file

Generate a new token on the VPS and copy it directly into the protected file. Do not paste it into chat, a ticket, or a GitHub file.

```bash
python3 -c 'import secrets; print(secrets.token_urlsafe(48))'
sudoedit /etc/careeros/app.env
```

Put only this setting in `/etc/careeros/app.env`:

```text
CAREEROS_API_TOKEN=PASTE_THE_NEW_RANDOM_VALUE_HERE
```

Then secure and check the file:

```bash
sudo chown root:root /etc/careeros/app.env
sudo chmod 600 /etc/careeros/app.env
```

Start CareerOS by explicitly pointing Compose at that file:

```bash
cd /opt/careeros
sudo docker compose --env-file /etc/careeros/app.env up --build -d
sudo docker compose --env-file /etc/careeros/app.env ps
```

The file is outside the repository. Do not copy the local `.env` file to the VPS.

## 4. Set up encrypted off-host backups

On a trusted personal computer, create an `age` key pair and keep the private key in a password manager or encrypted offline storage. Never put the private key on the VPS or in the backup bucket.

```bash
age-keygen -o "$HOME/careeros-backup-key.txt"
chmod 600 "$HOME/careeros-backup-key.txt"
age-keygen -y "$HOME/careeros-backup-key.txt"
```

Copy only the printed public recipient beginning with `age1` to the VPS backup environment file. Create a private R2 bucket with public access disabled and create a bucket-scoped object read/write token. Configure `rclone` on the VPS with the Cloudflare provider, the account's R2 endpoint, and that token. Keep the rclone config outside the repository and root-readable only. The rclone S3 backend supports Cloudflare R2 and documents the setup fields in its [R2 configuration guide](https://rclone.org/s3/#cloudflare-r2).

```bash
sudo RCLONE_CONFIG=/etc/careeros/rclone.conf rclone config
sudo chown root:root /etc/careeros/rclone.conf
sudo chmod 600 /etc/careeros/rclone.conf
```

Create `/etc/careeros/backup.env` with the following settings. Replace the example remote with the name and bucket path configured in rclone. The heartbeat URL is a secret and should also be created in the monitoring service.

```text
AGE_RECIPIENT=age1replace_with_public_recipient
CAREEROS_APP_ENV_FILE=/etc/careeros/app.env
CAREEROS_BACKUP_DIR=/var/backups/careeros
CAREEROS_BACKUP_REMOTE=r2:careeros-backups/careeros
CAREEROS_BACKUP_RETENTION_DAYS=30
CAREEROS_BACKUP_HEARTBEAT_URL=https://heartbeat.example/replace_with_backup_monitor_key
RCLONE_CONFIG=/etc/careeros/rclone.conf
```

Protect that file with `sudo chown root:root /etc/careeros/backup.env` and `sudo chmod 600 /etc/careeros/backup.env`. In R2, add a lifecycle rule to expire the `careeros/` prefix after 30 days. The public development URL must remain disabled. The script also retains a short local staging copy. The uploaded objects are encrypted with `age` before they leave the VPS.

The script verifies that the uploaded object can be found before reporting success. A failed backup, upload, or backup heartbeat exits with an error. After installing the systemd unit in the next section, trigger one backup and confirm it appears in the private bucket.

## 5. Configure health and backup alerts

In [Better Stack Heartbeats](https://betterstack.com/docs/uptime/cron-and-heartbeat-monitor/), create two separate monitors. Set the health heartbeat to a one-minute interval with a few minutes of grace. Set the backup heartbeat to a daily schedule with at least 26 hours of grace because the backup timer runs once per day and may be delayed by up to ten minutes. Put the health heartbeat URL in `/etc/careeros/ops.env`:

```text
CAREEROS_HEALTH_HEARTBEAT_URL=https://heartbeat.example/replace_with_health_monitor_key
CAREEROS_DISK_WARN_PERCENT=85
```

Secure it with `sudo chown root:root /etc/careeros/ops.env` and `sudo chmod 600 /etc/careeros/ops.env`. The health script checks both local health routes and the root and backup-staging filesystem usage before sending a heartbeat. At 85 percent disk use it stops the heartbeat so the monitor alerts. It never prints the heartbeat URL.

Install and enable the included systemd timers:

```bash
sudo cp /opt/careeros/deploy/systemd/careeros-backup.service /etc/systemd/system/
sudo cp /opt/careeros/deploy/systemd/careeros-backup.timer /etc/systemd/system/
sudo cp /opt/careeros/deploy/systemd/careeros-health-heartbeat.service /etc/systemd/system/
sudo cp /opt/careeros/deploy/systemd/careeros-health-heartbeat.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now careeros-backup.timer careeros-health-heartbeat.timer
```

The systemd backup service uses the root-owned Docker socket and is therefore a privileged service. Keep the unit and environment files owned by root. The monitoring service receives only heartbeat events, not resume or application data. Use the provider's disk metric alert as a second signal when available.

Check timers and trigger a test:

```bash
sudo systemctl list-timers 'careeros-*'
sudo systemctl start careeros-health-heartbeat.service
sudo systemctl start careeros-backup.service
sudo systemctl status careeros-health-heartbeat.service careeros-backup.service
```

Use the monitor's test alert feature, or temporarily stop CareerOS and confirm a missed health heartbeat alerts you. Start it again immediately afterward.

## 6. Run the deployment checks

Run the host preflight. It checks root-only environment files, the token length, required backup settings, and that Compose publishes only loopback ports. It does not replace the provider firewall or Tailscale policy review.

```bash
cd /opt/careeros
sudo ./scripts/host-preflight.sh
```

Before adding real candidate data, confirm all of the following:

- The dashboard works from your Tailscale-connected device.
- A device outside your tailnet cannot open the Tailscale URL.
- The VPS public address does not accept connections on ports 8501 or 18000.
- The provider firewall has no public rule for the dashboard or API.
- The scheduled encrypted backup appears in the private bucket.
- You can decrypt a copied backup on your trusted computer and `PRAGMA integrity_check` returns `ok` after restore into a clean volume.
- The health and missed-backup heartbeat alerts reach you.

Keep the app single-instance with SQLite. Multi-user accounts, tenant isolation, and PostgreSQL remain a later stage.

## Rollback

If a deployment fails, stop the services without deleting the volume, keep the encrypted backup, and return to the last known working application revision. Do not run `docker compose down -v`. Use [deployment.md](deployment.md) and [operations-runbook.md](operations-runbook.md) for restore and recovery steps.
