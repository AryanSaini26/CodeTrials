# Remediation proof format

An independently verifiable, HMAC-signed record (key from `CODETRIALS_REMEDIATION_KEY`)
that binds the finding, exploitability proof, plan, attempt, verification report, risk
delta, and linked policy/context/kernel/ACV/AI-SBOM/evidence hashes to the decision.

## Schema
```json
{
  "proof_version": "1.0",
  "proof_id": "ctrpf_...",
  "finding_hash": "...",
  "scanner_source": "codeql|semgrep|npm_audit|pip_audit|osv|secret_scan|custom",
  "exploitability_proof_hash": "...",
  "remediation_plan_hash": "...",
  "patch_attempt_hash": "...",
  "verification_report_hash": "...",
  "risk_delta_hash": "...",
  "policy_proof_hash": "...",
  "context_proof_hash": "...",
  "kernel_proof_hash": "...",
  "acv_package_hash": "...",
  "ai_sbom_hash": "...",
  "evidence_bundle_hash": "...",
  "decision": "verified_fix|not_fixed|blocked_unsafe_patch|requires_approval|unsupported",
  "reason_codes": [],
  "signature": "..."
}
```

Verification recomputes the signature, so tampering with any bound hash, the decision, or a
reason code is detected. `remediate proof bundle` writes an offline-verifiable zip.
