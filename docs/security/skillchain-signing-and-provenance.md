# Skillchain signing and provenance

## Signing

`sign_package` computes an HMAC-SHA256 over a canonical payload of `{package_id, manifest_hash,
content_hash, provenance_hash}` using `CODETRIALS_AGENTOPS_KEY` (default
`codetrials-local-agentops-key`). `verify_package` recomputes the payload from the package and
compares with `hmac.compare_digest`; any change to the manifest, content, or provenance invalidates
the signature. `--require-provenance` additionally fails if provenance is absent.

## Provenance

`generate_provenance` binds hashes of the source WorkGraph/playbook/evidence/proof, the manifest,
Skill-BOM, conformance, scan, sandbox validation, an author-identity hash, and a timestamp. It never
carries raw source.

## Proofs

- **Skillchain proof** (`ctscpf_...`) binds package, manifest, conformance, permissions, SBOM, scan,
  compatibility, sandbox, provenance, signature, and install-plan hashes, plus a decision and reason
  codes, under one HMAC signature.
- **Install proof** (`ctinpf_...`) binds package, registry entry, signature, provenance, SBOM, scan,
  compatibility, sandbox, install plan, and install manifest hashes.

Both verify by recomputation; tampering with any bound artifact fails verification. Public-safe:
hashes, a decision, reason codes, and a signature only.
