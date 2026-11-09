#!/usr/bin/env bash
# Polls `docker compose ps` until every service in the given compose project reports healthy, or
# times out. Used by CI (.github/workflows/ci.yml) and runnable locally the same way.
#
# Usage: scripts/wait-for-compose-health.sh [max_attempts] [sleep_seconds]
set -euo pipefail

max_attempts="${1:-30}"
sleep_seconds="${2:-3}"

for attempt in $(seq 1 "$max_attempts"); do
  status=$(docker compose ps --format json | python3 -c '
import json
import sys

for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    entry = json.loads(line)
    print(entry["Service"], entry.get("Health", "n/a"))
')
  echo "[attempt $attempt/$max_attempts] $status"

  total=$(echo "$status" | wc -l | tr -d ' ')
  # Leading space anchors on the whole "Health" value, not just a suffix: "unhealthy" ends in the
  # substring "healthy" too, so a bare `grep -c "healthy$"` would miscount it as healthy.
  healthy=$(echo "$status" | grep -c " healthy$" || true)
  if [ "$total" -gt 0 ] && [ "$healthy" = "$total" ]; then
    echo "All $total service(s) healthy."
    exit 0
  fi

  sleep "$sleep_seconds"
done

echo "::error::Services did not become healthy within $((max_attempts * sleep_seconds))s." >&2
docker compose logs
exit 1
