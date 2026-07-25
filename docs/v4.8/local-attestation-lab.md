# Local attestation lab

The v4.8 lab models seven distinct roles: artifact builder, runtime deployer,
attester, verifier, relying party, secret provider, and protected service.
`run_local_lab()` emits a source-free event for each role.

The default lab is deterministic, offline, and explicitly labeled
`software_emulated_non_hardware`. It cannot satisfy a production policy that
requires hardware-backed evidence. Secret release is a dry-run decision and no
secret bytes are created or persisted.

`run_modified_runtime_demo()` compares an admitted baseline with a runtime whose
artifact measurement changes after deployment. The changed runtime is denied,
its dry-run secret release is refused, the protected HTTP sidecar rejects the
runtime-bound permit, and a direct path without a permit is reported as bypass.

The optional cloud references are under `deploy/attestation/`; they are never
created by tests. Offline vendor fixtures live under
`fixtures/attestation/evidence/`.
