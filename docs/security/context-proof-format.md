# Context proof format

A context proof is an independently verifiable record of *why* an action was allowed,
blocked, staged, or approval-gated. It binds the hashes of the inputs to the decision
and is signed with HMAC-SHA256.

## Fields

```json
{
  "proof_version": "1.0",
  "proof_id": "...",
  "runtime_session_id": "...",
  "intent_hash": "...",
  "policy_hash": "...",
  "context_graph_hash": "...",
  "influence_report_hash": "...",
  "tool_policy_hash": "...",
  "decision": "block",
  "reason_codes": ["POISONED_CONTEXT_TO_NETWORK_REQUEST"],
  "matched_rules": ["..."],
  "evidence_hashes": {"graph": "...", "influence": "..."},
  "signature": "..."
}
```

## Verification

`codetrials context proof verify <file>` recomputes the signature. Tampering with any
hash, the decision, or a reason code breaks verification. The proof contains only
hashes, categories, and reason codes — never raw context. Verification is also
available offline and via the SDK (`verify_context_proof`).
