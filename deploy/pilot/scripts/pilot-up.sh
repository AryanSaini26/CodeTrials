#!/usr/bin/env bash
# Start the pilot appliance. Dry-run by default; pass --confirm to actually run docker compose.
set -euo pipefail
if [[ "${1:-}" == "--confirm" ]]; then
  codetrials pilot-appliance start --confirm --no-dry-run
  docker compose -f compose.yaml up -d
else
  codetrials pilot-appliance start --dry-run
  echo "Dry run only. Re-run with --confirm to start docker compose."
fi
