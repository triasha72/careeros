#!/usr/bin/env bash
set -euo pipefail

app_env="${CAREEROS_APP_ENV_FILE:-/etc/careeros/app.env}"
backup_env="${CAREEROS_BACKUP_ENV_FILE:-/etc/careeros/backup.env}"
ops_env="${CAREEROS_OPS_ENV_FILE:-/etc/careeros/ops.env}"

if [[ "$(uname -s)" != Linux ]]; then
  echo "This preflight is for the Linux VPS deployment." >&2
  exit 2
fi

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Run this preflight with sudo so it can check protected environment files." >&2
  exit 2
fi

for command_name in docker tailscale curl age rclone python3; do
  command -v "$command_name" >/dev/null || {
    echo "Missing required host command: $command_name" >&2
    exit 1
  }
done

check_private_root_file() {
  local path="$1"
  local description="$2"
  if [[ ! -f "$path" ]]; then
    echo "$description is missing: $path" >&2
    return 1
  fi
  local owner mode permissions
  owner="$(stat -c '%U' "$path")"
  mode="$(stat -c '%a' "$path")"
  if [[ "$owner" != root ]]; then
    echo "$description must be owned by root." >&2
    return 1
  fi
  permissions=$((8#$mode))
  if (( permissions & 077 )); then
    echo "$description must not be readable or writable by group or other users." >&2
    return 1
  fi
}

check_private_root_file "$app_env" "CareerOS environment file"
check_private_root_file "$backup_env" "Backup environment file"
check_private_root_file "$ops_env" "Operations environment file"

if ! grep -Eq '^CAREEROS_API_TOKEN=.{32,}$' "$app_env"; then
  echo "CareerOS environment file must contain a token of at least 32 characters." >&2
  exit 1
fi
for required_key in AGE_RECIPIENT CAREEROS_BACKUP_DIR CAREEROS_BACKUP_REMOTE CAREEROS_BACKUP_HEARTBEAT_URL; do
  if ! grep -Eq "^${required_key}=.+$" "$backup_env"; then
    echo "Backup environment file is missing $required_key." >&2
    exit 1
  fi
done
if ! grep -Eq '^CAREEROS_HEALTH_HEARTBEAT_URL=.+$' "$ops_env"; then
  echo "Operations environment file is missing CAREEROS_HEALTH_HEARTBEAT_URL." >&2
  exit 1
fi

if ! docker compose version >/dev/null 2>&1; then
  echo "Docker Compose v2 is required." >&2
  exit 1
fi

# Compose may interpolate secrets. Keep its rendered configuration in a pipe and
# report only a generic result, never the values.
if ! docker compose --env-file "$app_env" config --format json 2>/dev/null | python3 -c '
import json, sys
config=json.load(sys.stdin)
services=config.get("services", {})
for name in ("careeros", "dashboard"):
    if name not in services:
        raise SystemExit(1)
    ports=services[name].get("ports", [])
    if not ports or any(port.get("host_ip") != "127.0.0.1" for port in ports):
        raise SystemExit(1)
' >/dev/null 2>&1; then
  echo "Compose could not be rendered safely or a service port is not loopback-only." >&2
  exit 1
fi

if ! tailscale status >/dev/null 2>&1; then
  echo "Tailscale is not connected. Complete device sign-in before deployment." >&2
  exit 1
fi

echo "Preflight passed. Still verify the VPS firewall, Tailscale Serve URL, and access from a device outside your tailnet before storing real data."
