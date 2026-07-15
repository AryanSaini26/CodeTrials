# Risk drift detector (v3.8)

The risk drift detector compares two posture snapshots and reports what changed in AI-agent risk
posture — as drift categories with severity buckets. It compares **buckets and hashes only**; it
never diffs raw content. A missing previous snapshot is handled as baseline creation.

## Drift categories

`new_high_risk_agent`, `new_stale_authorization`, `new_orphaned_agent`, `new_overbroad_credential`,
`new_untrusted_mcp_tool`, `new_mcp_auth_regression`, `new_tool_drift_signal`,
`new_permission_expansion`, `new_unblocked_exposure_path`, `new_blast_radius_increase`,
`new_agentic_change_without_proof`, `new_github_ci_scope_expansion`, `new_scanner_evidence_missing`,
`new_trust_gap`, `new_adr_incident_category`, `new_proof_failure`, `unknown_drift`.

## How it works

For each risk dimension, a worsening bucket maps to drift categories with severity equal to the new
bucket. A control/detection coverage loss and a proof valid-to-invalid transition (critical) are
also drift. Newly missing sources are evidence drift. The worst severity drives the reason code;
`critical` emits `CONTROL_TOWER_DRIFT_CRITICAL`.

```console
codetrials control-tower drift compare --previous previous.json --current current.json --out risk-drift.json
codetrials control-tower drift explain risk-drift.json
```

Drift categories and severity buckets only — no source, names, URLs, paths, or secrets.
