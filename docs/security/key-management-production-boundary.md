# Key-management production boundary

Development signing exists for fixtures and local demos only. v4.4.1 production-pilot mode must
refuse:

- fixture signing;
- shared-secret signing for cross-organization proof;
- development Ed25519 signing;
- any signer that is not independently verifiable;
- any signer that is not managed in production mode.

The first managed signing reference is Google Cloud KMS through a provider-neutral transport seam.
The CodeTrials provider stores no private key material and exposes only public verification material,
key-version metadata, health status, and source-free fingerprints. Tests use a mock transport; live
KMS calls require explicit pilot configuration and human approval.

Useful checks:

```bash
uv run codetrials commercial production-pilot signing-check --mode production --provider gcp-kms
uv run codetrials commercial production-pilot signing-check --mode production --provider development
uv run codetrials commercial production-pilot signing-check --mode production --provider fixture
```

The first command should pass with the mocked reference integration. The development and fixture
commands should fail closed.
