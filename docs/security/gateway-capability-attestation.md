# Gateway capability attestation

Attestation (`attestation`) verifies what a tool/server claims it can do, binding declared
capabilities/permissions to an HMAC signature and (where available) Skillchain package/SBOM/
provenance hashes.

- A tool with a **valid** signature status yields a signed attestation whose signature verifies.
- A **missing** signature yields a `missing` attestation (`GATEWAY_TOOL_UNATTESTED`) — the policy
  engine requires attestation, so the call becomes `gateway_attestation_required`.
- An **invalid** signature yields an `invalid` attestation (`GATEWAY_TOOL_SIGNATURE_INVALID`) — the
  call becomes `gateway_signature_invalid`.

`attest verify` recomputes the signature; tampering fails. Skillchain package signatures are reused
where available. Public-safe: subject hashes, categories, and a verification status.
