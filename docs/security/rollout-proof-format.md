# Rollout proof format

The rollout proof binds every rollout artifact into one HMAC-SHA256 signature over canonical JSON.
Verification recomputes the signature; tampering with any bound artifact invalidates it. It uses the
same key as the AgentOps proof (`CODETRIALS_AGENTOPS_KEY`, with a local default).

## Schema

```json
{
  "proof_version": "1.0",
  "proof_id": "ctrolloutpf_...",
  "created_at": "...",
  "codetrials_version": "...",
  "collected_evidence_hash": "...",
  "agent_census_hash": "...",
  "adoption_hash": "...",
  "retention_hash": "...",
  "cost_analysis_hash": "...",
  "value_proxy_hash": "...",
  "risk_analysis_hash": "...",
  "policy_compliance_hash": "...",
  "portfolio_recommendation_hash": "...",
  "simulation_hash": "...",
  "recommendation_hash": "...",
  "decision": "expand_agent | restrict_agent | needs_more_evidence | ...",
  "reason_codes": [],
  "signature": "..."
}
```

## Rules

- Building a proof requires collected evidence and a portfolio or recommendation artifact.
- Each hash is a SHA-256 over the canonical JSON of the corresponding public-safe artifact.
- `verify_rollout_proof` recomputes the HMAC over the proof (minus its signature) and compares with
  `hmac.compare_digest`.
- The proof is public-safe: only hashes, a decision, reason codes, and a signature.

Verify with `codetrials rollout proof verify <file>`; bundle with `codetrials rollout proof bundle`.
