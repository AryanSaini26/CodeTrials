# Trust evidence index

`src/codetrials/trust/evidence.py` scans `.codetrials/<area>/latest` (and `.codetrials/readiness`)
for governance-relevant evidence — proofs, audit logs, policies, reports, readiness, incidents — and
builds a public-safe index.

## Generic proof verification

Every CodeTrials proof signs its *dict-without-signature* with the same `sign_canonical`. So the
index verifies any area's proof generically: it loads the stored proof JSON, removes the `signature`
field, and recomputes `verify_signature(body, signature)`. This gives a `valid / invalid / missing /
unknown` status per proof without coupling to each area's dataclass.

## Index entry

```json
{
  "evidence_id": "cttrustev_...",
  "source_system": "adr|gateway|enterprise|redteam|skillchain|workgraph|agentops|unknown",
  "evidence_category": "proof|audit_log|policy|report|readiness|incident|unknown",
  "artifact_hash": "...",
  "proof_status": "valid|invalid|missing|unknown",
  "created_at": "...",
  "freshness_bucket": "fresh|current|stale|unknown",
  "public_safe_summary": "..."
}
```

`verify_index` recomputes the index hash from entries; a tampered index fails. Missing evidence is
recorded (not hidden); invalid proofs are represented honestly. The index never contains raw
payloads, file paths, or private data.
