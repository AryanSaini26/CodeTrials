# Attestation appraisal policy

Appraisal Policy v1 deterministically binds accepted providers/platforms, evidence and component
requirements, reference sets, endorsements, debug and TCB rules, freshness, provenance, workload
identity, and fail-closed behavior.

Negotiation may only narrow provider/platform trust, add requirements, or shorten freshness.
Downgrades are rejected with explicit reasons. Runtime Attestation Results are signed and always
include verified/failed claims, missing evidence, endorsements, references, limitations, and the
required next action. Relying parties admit only a signature-valid `verified` result.
