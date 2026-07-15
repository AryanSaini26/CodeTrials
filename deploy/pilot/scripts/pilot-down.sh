#!/usr/bin/env bash
# Stop the pilot appliance. Dry-run by default; pass --confirm to actually stop.
set -euo pipefail
if [[ "${1:-}" == "--confirm" ]]; then
  codetrials pilot-appliance stop --confirm --no-dry-run
  docker compose -f compose.yaml down
else
  codetrials pilot-appliance stop --dry-run
  echo "Dry run only. Re-run with --confirm to stop docker compose."
fi
