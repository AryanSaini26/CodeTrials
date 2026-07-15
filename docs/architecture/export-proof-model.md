# Export proof model

The export proof is an HMAC-signed attestation over exactly what would be routed. It is verified
generically (pop the signature, recompute over the canonical payload) like every other CodeTrials
proof, reusing `gateway.common.sign_canonical`/`verify_signature`.

## What the proof covers

- finding hash
- routing evidence hash
- destination profile hash
- routing decision hash
- normalized event hash (OCSF/ECS payload)
- preview payload hash
- privacy validation hash
- export mode bucket
- timestamp bucket

## What the proof means

The proof verifies **what would be routed**, not global runtime safety. It does not deliver alerts,
tickets, or events, and it does not attest that the destination received anything. Signing
source-free artifact hashes only, it lets a reviewer confirm exactly which source-free evidence was
prepared for routing.

## Verification and tampering

`verify_export_proof` returns true only when the signature verifies, `proof_status` is
`route_proof_valid`, and no required artifact is missing. Tampering with any covered hash, the
signature, or a required artifact fails verification. A failed privacy validation makes the proof
invalid.

## Source-free guarantee

The proof carries hashes, buckets, and a signature only. It passes the `evidence_router/privacy.py`
guard and never contains source, destinations, tokens, or identifiers.
