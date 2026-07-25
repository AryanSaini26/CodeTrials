# Attestation-gated secret release

Secret release is dry-run by default. Real fixture release requires both broker configuration and an
explicit confirmation; production cloud/KMS/KBS access remains behind the provider-neutral adapter.
Policies bind the secret category, runtime policy, manifest, workload identity, freshness, audience,
lease limit, rotation, and revocation behavior.

Sealed configuration artifacts contain only hashes and workload-key bindings. Leases and signed
receipts contain secret-reference hashes, never values. Drift or failed re-attestation revokes all
future releases for the affected identity and result.
