# AgentOps Proof Format

The AgentOps proof makes a routing/monitoring/intervention decision independently verifiable.

## Schema

```json
{
  "proof_version": "1.0",
  "proof_id": "ctagentopspf_...",
  "created_at": "...",
  "codetrials_version": "...",
  "task_hash": "...",
  "classified_task_hash": "...",
  "benchmark_hash": "...",
  "trust_model_hash": "...",
  "routing_policy_hash": "...",
  "routing_decision_hash": "...",
  "trace_features_hash": "...",
  "monitor_result_hash": "...",
  "intervention_hash": "...",
  "decision": "monitor_pause",
  "reason_codes": [],
  "signature": "..."
}
```

## Signing and verification

- Each `*_hash` is a SHA-256 over canonical JSON of the bound artifact (empty string when absent).
- The `signature` is HMAC-SHA256 over canonical JSON of the proof **without** the signature field,
  keyed by `CODETRIALS_AGENTOPS_KEY` (a local default is used if unset).
- Verification recomputes the signature and compares with `hmac.compare_digest`. Tampering with any
  bound artifact — or with any hash in the proof — invalidates it.

## Requirements

- A proof requires at least a routing decision or a monitor result.
- `require_benchmark` / `require_trust_model` can force those artifacts to be present.
- The decision is taken from the monitor result when present, otherwise the routing decision.

## CLI

```bash
codetrials agentops proof latest --out agentops-proof.json
codetrials agentops proof verify agentops-proof.json
codetrials agentops proof explain agentops-proof.json
codetrials agentops proof bundle latest --out agentops-proof-bundle.zip
```

The bundle contains the proof and a public-safe manifest of artifact hashes only.
