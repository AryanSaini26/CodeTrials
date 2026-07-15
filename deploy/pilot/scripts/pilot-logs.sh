#!/usr/bin/env bash
# Show planned log commands (dry-run) for the pilot appliance.
set -euo pipefail
codetrials pilot-appliance logs --dry-run
echo "Run: docker compose -f compose.yaml logs -f"
