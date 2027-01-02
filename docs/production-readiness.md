# Production-readiness checklist

CareerOS is being prepared for private use by one person. Repository code and a running service are different things. This checklist records what the repository supports and what still needs to be configured or confirmed on the actual host.

## In place in the repository

- Docker Compose runs the API and dashboard on loopback ports, checks their health, and restarts stopped containers.
- The API uses a required access token in production mode.
- VPS setup instructions keep the service private behind Tailscale and advise against public port access.
- The backup script creates an encrypted snapshot, uploads it to a configured remote, checks that the upload exists, and reports failure.
- Systemd examples schedule backups and send a health heartbeat only after service and disk checks pass.
- The operations runbook covers unhealthy services, failed upgrades, and database recovery.
- Job postings keep source labels. Duplicate checks use external IDs or normalized posting URLs. Normalization removes common tracking parameters while preserving role-specific query values.

These are repository features. They do not confirm that a host or external service has been configured.

## Still to confirm on the private host

Complete these steps before storing important application data on a remote host:

1. Record the provider, region, instance size, OS version, and deployed Git commit in a private operations note.
2. Confirm SSH uses a key, the provider firewall exposes no app ports, and administrative access works through the private network.
3. Confirm only the intended personal devices can reach the dashboard over Tailscale. Keep the API port private.
4. Store the application token and monitoring configuration in root-owned files with permissions set to 600. Keep them out of the repository, shell history, screenshots, and chat.
5. Configure an encrypted off-host backup destination and separate backup encryption key. Confirm the storage bucket is private and has a retention rule.
6. Run a backup and confirm its encrypted object exists off-host.
7. Restore a copy into an isolated, empty volume. Run SQLite integrity checking, inspect representative records, and record the restore duration and snapshot age.
8. Configure health and missed-backup alerts to an address or device you monitor. Trigger a test alert for each monitor.
9. Reboot the host and confirm the containers and timers return automatically.
10. Confirm GitHub Actions is green for the deployed commit and check both service health routes after deployment.

Never paste environment files, API tokens, backup keys, full request logs, or resume text into issues or public documentation.

## Release boundary

A successful restore drill and confirmed alerts are required before treating remote private hosting as dependable. Keep the deployment single-user with SQLite. Public multi-user release needs separate sign-in, ownership checks on every record, privacy review, and load testing. Do not expose the current shared-token setup as a public service.

Company career pages and job boards vary by market. CareerOS currently opens public search links for the selected market and lets you save a posting after reviewing it yourself. Automatic imports should be added only when a source provides an allowed feed or documented integration.
