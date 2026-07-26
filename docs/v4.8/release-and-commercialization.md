# v4.8 release, API, SDK, and commercialization boundary

CodeTrials v4.8 is a technically complete, offline-first Verifiable Agent Runtime milestone. It
does not claim that a customer deployed it, that fixture evidence is hardware-backed, or that a paid
pilot, annual contract, or recurring revenue exists.

## Release surfaces

The local FastAPI host exposes `/api/attestation/v1` with source-free areas for manifests,
provenance, references, endorsements, evidence, verification, results, workload identity, secret
release, receipts, monitoring, provider status, and readiness. Optional bearer-token enforcement is
available to embedding applications. Live evidence collection and external secret release remain
disabled by default.

`codetrials.attestation.sdk.AttestationClient` provides the same local vocabulary without a network
dependency. `sdk/typescript/src/attestation.ts` provides an HTTP client with the same area names and
uses the shared cross-language golden vector. `codetrials-verify` recognizes the Runtime Reference
Manifest, Provenance Verification Result, Reference Appraisal Bundle, Runtime Attestation Result,
Attested Workload Identity, Secret Release Receipt, Attested Execution Receipt, and Composite
Attestation Result. Fixture signatures are test-only; portable Ed25519 artifacts are verified from
embedded public material.

The focused `/attestation/*` frontend is a demonstration surface. It shows source-free categories,
hashes, decisions, limitations, reason codes, and trust boundaries. It does not render raw evidence,
secret values, private participant identifiers, or a private commercial workspace.

## Recommended paid pilot

Recruit one AI-agent vendor, one enterprise relying party, and one confidential-computing provider
for a paid, scoped pilot. Verify one build provenance chain and Runtime Manifest, attest one real
runtime, issue one workload identity, protect one MCP or API action, evaluate one secret release,
verify one execution receipt, and demonstrate that runtime drift revokes future permits and secret
release. End with a human annual gateway or SDK decision.

Technical checks cannot advance human commercial state. Private, git-ignored evidence must record
the required interviews, qualified participants and environment, signed scope, payment commitment,
pilot start and completion, annual proposal and decision, reference permission, and second qualified
opportunity. Without that evidence, `codetrials v4.8 readiness` reports `fixture_research`.

## Verification commands

```bash
uv sync --all-groups
uv run ruff check .
uv run pyright
uv run pytest
uv run codetrials release check

uv run codetrials attestation init
uv run codetrials attestation doctor
uv run codetrials attestation provenance verify \
  --artifact fixtures/attestation/artifacts/agent-image.json \
  --provenance fixtures/attestation/provenance/slsa.json
uv run codetrials attestation manifest build \
  --artifact fixtures/attestation/artifacts/agent-image.json \
  --model fixtures/attestation/models/model.json \
  --tools fixtures/attestation/tools/tool-bundle.json \
  --config fixtures/attestation/config/runtime.json \
  --policy fixtures/attestation/policies/runtime.yaml
uv run codetrials attestation evidence ingest \
  --provider gcp \
  --from fixtures/attestation/evidence/gcp-confidential-vm.json
uv run codetrials attestation gateway admit \
  --action fixtures/attestation/actions/mcp-mutation.json
uv run codetrials attestation receipt execution \
  --action fixtures/attestation/actions/mcp-mutation.json
uv run codetrials attestation receipt verify
uv run codetrials attestation reattest \
  --from fixtures/attestation/evidence/gcp-drifted.json
uv run codetrials attestation drift explain
uv run codetrials attestation gateway re-evaluate
uv run codetrials attestation demo run \
  --scenario modified-runtime-loses-secret-and-permit
uv run codetrials attestation-conformance run all
uv run codetrials attestation privacy-check
uv run codetrials v4.8 readiness
```

Manifest, reference, appraisal, identity, secret-release, and execution-receipt APIs remain
composable; their typed Python workflows are covered by the complete test suite. The CLI identity
and secret commands intentionally require explicit artifact paths rather than silently selecting
security-sensitive inputs.

## Known limitations

- Fixture and software-emulated modes prove product flow, not a trusted hardware root.
- AWS, Google Cloud, Azure, TPM, SPIFFE, NVIDIA GPU, and Confidential Containers support is offline,
  fixture, delegated, or experimental as declared in the compatibility matrix.
- The optional Google Confidential VM Terraform is a reference deployment and was not applied.
- Provider metadata refresh, certificate distribution, production signing, live evidence
  collection, and external secret managers remain deployment responsibilities.
- Experimental CoRIM, attested-inference, and signed-tool-call projections are not native trust
  sources.
- A hardware-backed protected action and commercial pilot require real external participants.

The required next human action is:

> Recruit one AI-agent vendor and one enterprise platform-security team for a paid pilot that runs
> the agent in Google Confidential Computing, AWS Nitro Enclaves, Azure Confidential Computing, or
> another independently attested runtime.
