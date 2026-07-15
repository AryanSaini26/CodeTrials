# Continuous Agentic Exposure Management — Control Tower (v3.8)

The Control Tower turns CodeTrials from a one-time assessment/proof system into a **continuous
control loop** for AI coding-agent risk. It answers one question and proves the answer over time:

> What changed in our AI-agent risk posture since the last snapshot, what got worse, what controls
> failed, what needs approval or remediation, and can we prove it?

## What it is — and is not

The Control Tower is the source-free continuous agentic-risk evidence layer. It is not hosted SaaS,
billing, a SIEM/SOAR, a ticketing system, a generic observability platform, a vulnerability scanner,
or IAM/SSO/PAM. It does not replace Splunk, Elastic, Datadog, Panther, Tines, Jira, Linear,
PagerDuty, or Slack — it complements them by producing source-free, signed continuous evidence and
**dry-run, confirm-gated** alert/ticket previews you can wire into those tools yourself. It never
runs a background daemon by default, never opens a real ticket, never sends a real event, and never
auto-remediates or auto-revokes real permissions.

## The continuous loop

```
Snapshot → Drift → Control Failure → SLO Breach → Triage → Mobilization → Proof
```

1. **Posture snapshot** (`snapshot.py`, `adapters.py`) — composes the source-free evidence of every
   CodeTrials system (Exposure, Identity, MCP Trust, Change, Live, Gateway, ADR, Trust, Sensor, Red
   Team, AgentOps, WorkGraph, Skillchain) into one source-free posture record.
2. **Risk drift** (`drift.py`) — compares the current snapshot to the previous one, by hash, to
   report what got worse as drift categories and severity buckets.
3. **Control validation** (`controls.py`) — validates 15 continuous controls against the snapshot.
4. **Policy SLOs** (`slo.py`) — evaluates 10 policy health objectives as met/at-risk/breached.
5. **Trends & triage** (`trends.py`, `triage.py`) — tracks posture/evidence/proof/control trends and
   prioritizes what to fix first with bucketed priority.
6. **Mobilization & exports** (`mobilization.py`, `exports.py`) — maps risk to owner categories in a
   dry-run plan and builds source-free, dry-run, confirm-gated alert/ticket previews.
7. **Digests** (`digests.py`) — weekly risk digest and monthly control report.
8. **Evidence & proof** (`evidence.py`, `proof.py`) — a source-free evidence bundle and an
   HMAC-signed continuous-monitoring proof, verified generically.
9. **Reports, feeds, API/SDK, frontend, schedules** — buyer/PR/CI artifacts, read-only feeds,
   `/api/control-tower/v1/*`, the `/control-tower` frontend area, and schedule templates (no daemon).

## Source-free invariant

Every persisted or served artifact carries only categories, buckets, hashes, reason codes, and
signatures. The shared `find_forbidden_keys` guard and the Control Tower `privacy.py` guard reject
raw alert/ticket destinations, webhook URLs, Slack/Jira/Linear/PagerDuty/SIEM identifiers, cloud/IAM
identifiers, secret-like values, and fake claims. See
[control-tower-privacy-boundaries.md](../security/control-tower-privacy-boundaries.md).

See also: [control-tower-snapshot-engine.md](control-tower-snapshot-engine.md),
[risk-drift-detector.md](risk-drift-detector.md),
[continuous-control-validation.md](continuous-control-validation.md),
[agentic-policy-slo.md](agentic-policy-slo.md),
[alert-ticket-export-boundaries.md](alert-ticket-export-boundaries.md), and the
[integration map](../engineering/v3.8-control-tower-integration-map.md).
