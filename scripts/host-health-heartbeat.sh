#!/usr/bin/env bash
set -euo pipefail

: "${CAREEROS_HEALTH_HEARTBEAT_URL:?Set the private monitor heartbeat URL in /etc/careeros/ops.env}"
disk_warn_percent="${CAREEROS_DISK_WARN_PERCENT:-85}"
if [[ ! "$disk_warn_percent" =~ ^[0-9]+$ ]] || (( disk_warn_percent < 50 || disk_warn_percent > 99 )); then
  echo "CAREEROS_DISK_WARN_PERCENT must be a whole number between 50 and 99." >&2
  exit 2
fi

check_local_health() {
  local url="$1"
  curl --fail --silent --max-time 8 --output /dev/null "$url"
}

if ! check_local_health "http://127.0.0.1:18000/health"; then
  echo "CareerOS API health check failed." >&2
  exit 1
fi

if ! check_local_health "http://127.0.0.1:8501/_stcore/health"; then
  echo "CareerOS dashboard health check failed." >&2
  exit 1
fi

if ! df -P / /var/backups/careeros | awk -v limit="$disk_warn_percent" 'NR > 1 { usage=$5; sub(/%$/, "", usage); if (usage + 0 >= limit) failed=1 } END { exit failed }'; then
  echo "CareerOS host or backup staging disk reached its warning threshold." >&2
  exit 1
fi

# The secret heartbeat URL is never printed, including on request failure.
if ! curl --fail --silent --max-time 8 --output /dev/null "$CAREEROS_HEALTH_HEARTBEAT_URL"; then
  echo "CareerOS is healthy, but its monitoring heartbeat could not be reported." >&2
  exit 1
fi
