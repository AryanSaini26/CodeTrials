# OCSF / ECS export model

The Evidence Router normalizes a source-free finding into schema-shaped **previews** of OCSF-style
and ECS-style events. These are not live provider payloads — they carry categories, buckets, hashes,
reason codes, and a `codetrials` custom namespace only.

## OCSF-style events

`to_ocsf` maps a finding category to an OCSF-style event schema category:

| Finding category | OCSF-style event |
| --- | --- |
| Control Tower drift / control failure / SLO breach | `ocsf_detection_finding` |
| Exposure critical path / blast radius | `ocsf_security_finding` |
| Identity stale authorization / orphaned agent | `ocsf_iam_analysis_finding` |
| ADR incident | `ocsf_incident_finding` |
| MCP untrusted tool | `ocsf_application_security_posture` |
| Proof failure / trust gap | `ocsf_security_finding` |

Each event carries a source-free severity bucket, a numeric `severity_id`, a `Findings` category, a
metadata block, and a `codetrials` extension namespace. No raw provider fields, destinations, or
identifiers appear.

## ECS-style events

`to_ecs` maps a finding into Elastic Common Schema style fields — `event.*`, `labels.*`, `tags`,
`risk.*`, `rule.*`, and `related.hash` — and puts the agentic-risk fields under a `codetrials.*`
custom namespace. Outcomes are represented as buckets, never raw values.

## Source-free guarantee

Both events pass the `evidence_router/privacy.py` guard. They include a `payload_hash` so an export
proof can attest exactly what would be routed. They are **not** live provider payloads and never
carry HEC tokens, API keys, indices, URLs, or destination identifiers.
