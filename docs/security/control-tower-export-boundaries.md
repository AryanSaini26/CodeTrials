# Control Tower — export & remediation boundaries (v3.8)

CodeTrials previews alerts, tickets, and remediation for agentic risk; it never delivers or applies
them. This document records the safety model.

## Dry-run and confirm-gated by default

- Alert/ticket exports are **dry-run** by default and **confirm-gated**. `export()` returns a
  dry-run scaffold unless explicitly allowed; even when nominally confirmed it records the intent of
  a source-free payload only — it makes no network call, opens no ticket, and sends no event.
- Remediation mobilization is **dry-run** and **confirm-gated**. `apply_plan` refuses to execute
  live by default; even when confirmed and allowed it only records intent for an out-of-band,
  confirm-gated operator tool. In tests it always stays a dry-run.
- `allow_background_daemon`, `allow_live_exports`, and `allow_live_remediation` default to **false**
  in the config, and a config that turns any on is **rejected**.

## What CodeTrials never does

- It never runs a background daemon by default.
- It never opens a real ticket.
- It never sends a real Slack/Jira/Linear/PagerDuty/SIEM event.
- It never auto-remediates live systems or auto-revokes real permissions.
- It never scans real clouds, identity providers, or networks.
- It never claims production monitoring, customers, revenue, compliance, certification, auditor
  approval, breach prevention, or exact ROI.

Application, if any, is scaffold-only and routes through existing confirm-gated systems (Gateway,
Identity revocation, MCP Trust) — never through the Control Tower module itself. Export delivery, if
any, is wired by the operator into their own transport — never by CodeTrials.
