# Agent Switching and Human Handoff

When the monitor flags a run, AgentOps recommends a safe fallback strategy and, when needed,
packages the risky work for a human.

## Fallback strategy

`build_fallback_plan` reads the routing decision (preferred/fallback agent) and the monitor result:

- `monitor_continue` → **continue**.
- `monitor_warn` / `monitor_pause` / `monitor_switch_agent` with an available fallback →
  **switch_to_fallback**.
- `monitor_require_human` / `monitor_block` / `monitor_rollback_attempt`, or no available fallback →
  **human_handoff**.

## Switching is confirm-gated

`switch-agent` recommends by default and only records a switch with `--confirm`. AgentOps never
auto-runs an agent, auto-switches a live run, or auto-rolls back production.

## Handoff package

`handoff` writes a public-safe package: `README.md`, `task-summary.json`, `routing-decision.json`,
`trace-summary.json`, `monitor-result.json`, `intervention.json`, `risky-signals.json`,
`suggested-next-steps.md`, and `evidence-hashes.json`. Everything is categories, buckets, decisions,
reason codes, and hashes — no source, diffs, prompts, logs, or paths.
