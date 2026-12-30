#!/usr/bin/env bash
set -euo pipefail

# Resolve caller files under the checked-out workspace, never in the action package.
resolve_input() {
  local file
  file="$(realpath -e -- "$GITHUB_WORKSPACE/$1")" || return 2
  [[ "$file" == "$GITHUB_WORKSPACE/"* && -f "$file" ]] || return 2
  printf '%s' "$file"
}
args=(--fail-on-rejection)
if [[ -n "${SESSION_HISTORY:-}" ]]; then
  history_file="$(resolve_input "$SESSION_HISTORY")"
  args+=(--session-history "$history_file")
fi
case "${ADJACENT_ONLY:-false}" in
  true) args+=(--adjacent-only) ;;
  false) ;;
  *) echo "Expected true or false for adjacent-only" >&2; exit 2 ;;
esac
if [[ -n "$SAMPLES" ]]; then
  sample="$(resolve_input "$SAMPLES")"
  args+=("$sample")
fi
if [[ -n "$CATALOG" ]]; then
  candidate="$(resolve_input "$CATALOG")"
  args+=(--catalog "$candidate")
fi
if [[ -n "$OLD_CATALOG" ]]; then
  baseline="$(resolve_input "$OLD_CATALOG")"
  args+=(--old-catalog "$baseline")
fi
case "${PLAN_REPLIES:-false}" in
  true) args+=(--plan-replies) ;;
  false) ;;
  *) echo "Expected true or false for plan-replies" >&2; exit 2 ;;
esac
case "$REPLAY" in
  true) args+=(--replay) ;;
  false) ;;
  *) echo "Expected true or false for replay" >&2; exit 2 ;;
esac

tool="$(realpath -- "$GITHUB_ACTION_PATH/../..")"
report="$(mktemp "$RUNNER_TEMP/check-release.XXXXXXXX.json")"
status=0
cd "$tool"
uv --no-config run --isolated --frozen --no-dev --extra mcp \
  python -I -m codetrials.entry check-release "${args[@]}" >"$report" || status=$?
verdict=error
if [[ -s "$report" ]]; then
  case "$status" in
    0) verdict=pass ;;
    1) verdict=block ;;
    2) verdict=review ;;
  esac
fi
printf 'verdict=%s\nreport=%s\n' "$verdict" "$report" >> "$GITHUB_OUTPUT"
printf '### CodeTrials MCP check\n\nResult **%s**\n' "$verdict" >> "$GITHUB_STEP_SUMMARY"
if [[ "$verdict" == error ]]; then exit 2; fi
cat "$report"
exit "$status"
