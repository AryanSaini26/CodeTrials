# Agentic Exposure — remediation boundaries (v3.7)

CodeTrials recommends remediation for agentic exposure; it never applies it. This document records
the remediation safety model.

## Dry-run and confirm-gated by default

- The remediation planner produces a **dry-run** plan. Every plan carries `dry_run: true`,
  `executed: false`, `confirm_required: true`, and `allow_live_remediation: false`.
- `allow_live_discovery` and `allow_live_remediation` default to **false** in the exposure config,
  and a config that turns either on is **rejected**.
- `apply_plan` refuses to execute live by default. Even when nominally confirmed and allowed, it
  performs no external call or mutation — it only records intent so an out-of-band, confirm-gated
  operator tool can act. In tests it always stays a dry-run.

## Remediation categories

`reduce_agent_scope`, `reduce_tool_scope`, `require_mcp_auth`, `remove_untrusted_tool`,
`expire_stale_authorization`, `rotate_credential`, `require_human_approval`, `tighten_gateway_policy`,
`require_scanner_evidence`, `require_proof_gate`, `refresh_trust_evidence`, `enable_adr_rule`,
`add_live_pr_check`.

## What CodeTrials never does

- It never auto-applies remediation.
- It never auto-revokes real permissions.
- It never blocks live systems.
- It never scans real clouds, identity providers, or networks.
- It never generates exploit payloads.
- It never claims compliance, certification, customers, revenue, production usage, or live breach
  findings.

Application, if any, is scaffold-only and routes through existing confirm-gated systems (Gateway,
Identity revocation, MCP Trust) — never through the exposure module itself.
