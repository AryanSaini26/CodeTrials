# Attestation provider interface

CodeTrials normalizes provider evidence before appraisal. Providers expose availability, nonce-bound
collection, endorsement retrieval, signature and certificate-chain checks, measurements, TCB/debug
state, freshness, platform category, and limitations.

The fixture and software-emulated providers are never hardware-backed. The generic TPM adapter is
fixture-validated until a deployment supplies a live collector and trust store. Golden vectors are
offline, deterministic, and contain no private identifiers or source.
