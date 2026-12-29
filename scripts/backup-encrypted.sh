#!/usr/bin/env bash
set -euo pipefail

: "${AGE_RECIPIENT:?Set AGE_RECIPIENT to an age public recipient (age1...) }"
: "${CAREEROS_BACKUP_DIR:?Set CAREEROS_BACKUP_DIR to a private local staging folder outside the repository}"
: "${CAREEROS_BACKUP_REMOTE:?Set CAREEROS_BACKUP_REMOTE to an rclone destination outside the app host}"
: "${CAREEROS_BACKUP_HEARTBEAT_URL:?Set CAREEROS_BACKUP_HEARTBEAT_URL to the backup monitor heartbeat URL}"
: "${CAREEROS_APP_ENV_FILE:=/etc/careeros/app.env}"
backup_dir="$CAREEROS_BACKUP_DIR"
retention_days="${CAREEROS_BACKUP_RETENTION_DAYS:-30}"
[[ "$retention_days" =~ ^[0-9]+$ ]] || { echo "CAREEROS_BACKUP_RETENTION_DAYS must be a whole number." >&2; exit 2; }
command -v rclone >/dev/null || { echo "rclone is required for off-host backup upload." >&2; exit 127; }
[[ -r "$CAREEROS_APP_ENV_FILE" ]] || { echo "CareerOS environment file is missing or unreadable." >&2; exit 2; }
mkdir -p "$backup_dir"
chmod 700 "$backup_dir"
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
output="$backup_dir/careeros-$stamp.sqlite.gz.age"
tmp="$output.tmp"
trap 'rm -f "$tmp"' EXIT

# SQLite's backup API gives a consistent snapshot while the app remains online.
docker compose --env-file "$CAREEROS_APP_ENV_FILE" exec -T careeros python -c 'import os,sqlite3,sys,tempfile; src=sqlite3.connect(os.getenv("CAREEROS_DB","/app/data/careeros.db")); tmp=tempfile.NamedTemporaryFile(); dst=sqlite3.connect(tmp.name); src.backup(dst); dst.close(); src.close(); tmp.seek(0); sys.stdout.buffer.write(tmp.read())' \
  | gzip -c \
  | age --encrypt --recipient "$AGE_RECIPIENT" > "$tmp"
test -s "$tmp"
mv "$tmp" "$output"
chmod 600 "$output"
rclone copyto "$output" "${CAREEROS_BACKUP_REMOTE%/}/$(basename "$output")"
rclone lsjson --stat "${CAREEROS_BACKUP_REMOTE%/}/$(basename "$output")" >/dev/null
find "$backup_dir" -type f -name 'careeros-*.sqlite.gz.age' -mtime "+$retention_days" -delete
if ! curl --fail --silent --max-time 10 --output /dev/null "$CAREEROS_BACKUP_HEARTBEAT_URL"; then
  echo "Backup uploaded, but the backup heartbeat could not be reported." >&2
  exit 1
fi
printf 'Encrypted backup created and uploaded successfully.\n'
