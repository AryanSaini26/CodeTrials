# ADR session model

`src/codetrials/adr/sessions.py` folds multi-source telemetry projections into normalized, public-safe
**agent sessions**. Sessions are correlated by agent identity hash where available; unattributed
telemetry (for example red-team history) is applied as shared context. When no agent is attributed, a
single honest unknown-agent session is emitted.

## Fields

```json
{
  "session_id": "ctadrsess_...",
  "schema_version": "1.0",
  "agent_identity_hash": "...",
  "agent_category": "coding|security|release|incident|custom|unknown",
  "source_systems": [],
  "time_window_bucket": "short|medium|long|unknown",
  "task_category": "backend_api|frontend_ui|ci_change|security_fix|unknown",
  "risk_domain": "standard|auth|payment|ci|infra|security|unknown",
  "tool_categories": [],
  "data_labels": [],
  "credential_scope_categories": [],
  "policy_decisions": [],
  "gateway_decisions": [],
  "signals": [],
  "evidence_hashes": [],
  "public_safe_summary": "..."
}
```

## Signals

The `signals` field is the normalized vocabulary detectors match against (for example
`secret_to_network_flow`, `unsigned_tool`, `revoked_skill_used`, `prior_redteam_similarity`). Signals
are derived from telemetry category tokens by a fixed mapping — never from raw payloads.

## Privacy

Sessions carry only categories, buckets, decisions, evidence hashes, and a redacted summary. No raw
payloads, prompts, diffs, paths, names, or secrets ever enter a session; every session passes the
forbidden-key check.
