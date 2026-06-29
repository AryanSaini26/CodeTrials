# Kernel proof format

A kernel proof is an independently verifiable record of an execution cell's containment
decisions, signed with HMAC-SHA256 (key from `CODETRIALS_KERNEL_KEY`, default local key).

## Schema
```json
{
  "proof_version": "1.0",
  "proof_id": "kproof_...",
  "created_at": "...",
  "codetrials_version": "...",
  "cell_id": "...",
  "backend": "hardened-container",
  "backend_attestation_hash": "...",
  "policy_hash": "...",
  "intent_hash": "...",
  "context_proof_hash": "...",
  "execution_manifest_hash": "...",
  "filesystem_report_hash": "...",
  "egress_report_hash": "...",
  "process_report_hash": "...",
  "secret_report_hash": "...",
  "resource_report_hash": "...",
  "acv_package_hash": "...",
  "ai_sbom_hash": "...",
  "decision": "block",
  "reason_codes": ["SECRET_ACCESS_DENIED", "NETWORK_EGRESS_DENIED"],
  "signature": "..."
}
```

## Verification
Verification recomputes the signature over the canonical JSON. Tampering with any bound
hash, the decision, a reason code, or the backend attestation breaks the signature. The
proof links to the Context Firewall proof, the ACV package, and the AI-SBOM when present.
It contains only hashes, categories, and reason codes — never raw context, paths, or
secrets.

CLI: `kernel proof latest --out kernel-proof.json`, `kernel proof verify <file>`,
`kernel proof explain <file>`.
