# Release Evidence Graph

A release decision is backed by a graph of public-safe artifacts, each linked to the next by
content hash. The release attestation binds the whole graph with one signature.

```
release-candidate ──┐
collected-evidence ─┤
risk-profile ───────┤
blast-radius ───────┼─→ release-attestation (HMAC-signed)
release-plan ───────┤        │
gate-result ────────┤        └─→ release-evidence-bundle.zip (hashed manifest)
monitor-pack ───────┤
outcome ────────────┤
rollback-plan ──────┘
```

## Nodes

| Node | Produced by | Key public-safe fields |
| --- | --- | --- |
| release-candidate | `collect` + `model` | source, change_type, agent_category, evidence_context_hash |
| collected-evidence | `collect` | per-kind present/verified/bucket/hash, missing list |
| service-map | `service_map` | service categories, owner categories (hashed) |
| blast-radius | `blast_radius` | buckets, sensitive-domain booleans |
| risk-profile | `risk_profile` | overall_risk, risk factors, required controls |
| release-plan | `plan` | strategy, approvals, monitors, checks, rollback_required |
| gate-result | `gate` | decision, reason codes, required actions, evidence hashes |
| monitor-pack | `monitor_pack` | monitor categories, SLO/security assertions, rollback triggers |
| telemetry-summary | `telemetry` | signal categories, baseline/current buckets, trend |
| outcome | `outcome` | decision, reason codes, rollback recommended/required |
| rollback-plan | `rollback` | rollback type, trigger reason codes, steps |
| release-attestation | `attestation` | per-artifact hash, decision, reason codes, signature |

## Edges

Every artifact is reduced to a SHA-256 over its canonical JSON inside the attestation; the
evidence bundle stores a manifest of member hashes. Tampering with any node breaks both the
attestation signature and the bundle manifest, so verification is local and offline. No edge
carries raw content — only hashes and the public-safe projections above.
