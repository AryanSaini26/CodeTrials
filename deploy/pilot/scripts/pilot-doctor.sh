#!/usr/bin/env bash
# Source-free pilot prerequisite doctor (wraps the CodeTrials CLI).
set -euo pipefail
echo "CodeTrials pilot appliance doctor"
command -v docker >/dev/null 2>&1 && echo "docker: available" || echo "docker: missing (optional)"
command -v uv >/dev/null 2>&1 && echo "uv: available" || echo "uv: missing"
codetrials pilot-appliance health || true
