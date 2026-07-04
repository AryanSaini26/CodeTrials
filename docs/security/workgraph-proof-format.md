# WorkGraph proof format

The WorkGraph proof binds every WorkGraph artifact into one HMAC-SHA256 signature over canonical
JSON. Verification recomputes the signature; tampering with any bound artifact invalidates it. It
uses the same key as the AgentOps/rollout proofs (`CODETRIALS_AGENTOPS_KEY`, with a local default).

## Schema

```json
{
  "proof_version": "1.0",
  "proof_id": "ctwgpf_...",
  "created_at": "...",
  "codetrials_version": "...",
  "requirement_hash": "...",
  "impact_hash": "...",
  "workgraph_hash": "...",
  "simulation_hash": "...",
  "routing_hash": "...",
  "guardrail_plan_hash": "...",
  "approval_plan_hash": "...",
  "execution_plan_hash": "...",
  "node_results_hash": "...",
  "node_verification_hash": "...",
  "integration_verification_hash": "...",
  "release_gate_hash": "...",
  "evidence_bundle_hash": "...",
  "decision": "graph_complete | graph_failed | graph_release_blocked | graph_approval_required",
  "reason_codes": [],
  "signature": "..."
}
```

## Rules

- Building a proof requires a workgraph and node results or verification.
- Each hash is a SHA-256 over the canonical JSON of the corresponding public-safe artifact.
- `verify_workgraph_proof` recomputes the HMAC over the proof (minus its signature) and compares
  with `hmac.compare_digest`.
- The proof is public-safe: only hashes, a decision, reason codes, and a signature.

Verify with `codetrials workgraph proof verify <file>`; bundle with `codetrials workgraph proof
bundle`. A separate evidence manifest and bundle (`codetrials workgraph evidence ...`) verify
individual artifact hashes.
