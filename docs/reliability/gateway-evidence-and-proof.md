# Gateway evidence and proof

## Evidence bundle

`evidence.build_evidence` links hashes of every gateway decision artifact (agent, tool, server,
attestation, permission verification, policy, context, credential plan/lease, call decision, DLP
labels, data-flow decision, approval, quarantine, kill event, session trace, incident feedback).
`evidence bundle` writes a portable zip; `evidence verify` recomputes hashes — tampering or a missing
required artifact fails.

## Proof

`proof.build_gateway_proof` binds those hashes plus a decision and reason codes under one
HMAC-SHA256 signature (`CODETRIALS_AGENTOPS_KEY`). `gateway proof verify` recomputes the signature;
tampering with the policy, call decision, or data-flow fails verification. Public-safe: hashes, a
decision, reason codes, and a signature only.
