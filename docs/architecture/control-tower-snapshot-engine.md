# Control Tower snapshot engine (v3.8)

A posture snapshot is the source-free backbone of continuous agentic exposure management. It composes
the already-source-free artifacts of every CodeTrials system into one posture record — categories,
buckets, and hashes only.

## Snapshot sources (13)

`exposure`, `identity`, `mcp_trust`, `change`, `live`, `gateway`, `adr`, `trust`, `sensor`,
`redteam`, `agentops`, `workgraph`, `skillchain`.

Each adapter (`adapters.py`) reads that system's source-free store artifacts and projects them into a
compact summary — a risk/status bucket, a proof-status bucket, and an artifact hash. Every identifier
is re-hashed; no upstream identifier is copied verbatim. A missing artifact is an advisory warning
(`present: False`), never a failure; malformed input is handled.

## Snapshot fields

`snapshot_hash`, `snapshot_period_bucket`, `source_categories_present`,
`source_categories_missing`, `artifact_hashes`, `proof_status_buckets`, `exposure_bucket`,
`identity_risk_bucket`, `mcp_risk_bucket`, `change_risk_bucket`, `live_risk_bucket`,
`gateway_control_bucket`, `adr_detection_bucket`, `trust_gap_bucket`, `evidence_freshness_bucket`,
`overall_risk_bucket`, and `reason_codes`.

When no source system has evidence, the snapshot is honestly reported as source-missing rather than
fabricated.

```console
codetrials control-tower snapshot create --from .codetrials --out posture-snapshot.json
codetrials control-tower snapshot validate posture-snapshot.json
codetrials control-tower snapshot explain posture-snapshot.json
```

Buckets, hashes, and reason codes only — no source, names, URLs, paths, or secrets.
