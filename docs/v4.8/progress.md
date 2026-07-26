# CodeTrials v4.8 progress

## Phase 0 — integration and technical scope

- [x] 001 Audit existing provenance, identity, Passport, permit, signal, evidence, proof, storage,
  policy, gateway, API, SDK, and frontend owners.
- [x] 002 Add the integration map and compatibility contract.
- [x] 003 Define the RATS-aligned product vocabulary and trust boundary.
- [x] 004 Document the modified-runtime-loss-of-access north-star demo.
- [x] 005 Add the fail-closed v4.8 feature gate.

## Phase 1 — attestation foundation

- [x] 006 Add the `attestation` CLI group.
- [x] 007 Add contained managed storage and atomic public writes.
- [x] 008 Add offline-first configuration profiles with production disabled.
- [x] 009 Add stable attestation reason codes.
- [x] 010 Add lifecycle, path, cleanup, and privacy tests.

## Remaining phases

## Phase 2 — build-to-runtime provenance

- [x] 011 Add generic content-addressed artifact identity.
- [x] 012 Appraise SLSA Provenance v1 structures and expected builder policy.
- [x] 013 Appraise in-toto Attestation Framework 1.2 statements and predicate allowlists.
- [x] 014 Validate OCI image manifest descriptors.
- [x] 015 Link SPDX/CycloneDX SBOM evidence by digest.
- [x] 016 Build the deterministic source-to-runtime provenance chain.
- [x] 017 Generate a signed source-free Provenance Verification Result.

- [x] Phase 3 — Runtime Reference Manifest (018–024): deterministic component, model, tool,
  sanitized configuration/policy, comparison, signing, and verification support implemented.
- [x] Phase 4 — reference values and endorsements (025–031): lifecycle, experimental CoRIM
  projection, explicit registries, conflict detection, and signed appraisal implemented.
- [x] Phase 5 — provider interface (032–037): normalized collection/verification contract,
  deterministic fixture and software-only providers, TPM quote adapter, capabilities, and golden
  vectors implemented.
- [x] Phase 6 — cloud and workload adapters (038–044): AWS, GCP, Azure, SPIFFE, NVIDIA GPU,
  Confidential Containers/Trustee offline adapters and compatibility matrix implemented.
- [x] Phase 7 — composite attestation (045–050): nested component evidence, conditional
  completeness, nonce/freshness checks, weakest-link evaluation, and signed results implemented.
- [x] Phase 8 — verifier and appraisal policy (051–057): deterministic policy compilation,
  evidence/relying-party appraisal, explanations, no-downgrade negotiation, and signed results
  implemented.
- [x] Phase 9 — attested workload identity (058–064): ephemeral workload keys, signed issuance and
  verification, evidence/manifest bindings, rotation, suspension/revocation, and anti-reuse added.
- [x] Phase 10 — attestation-gated secret release (065–071): policy, provider seam, dry-run and
  confirmed fixture release, sealed bundles, leases, drift revocation, and receipts implemented.
- [x] Phase 11 — Attested Execution Receipts (072–080): native tool/model/delegation receipts,
  chaining, replay/substitution protection, offline verification, and experimental projections.
- [x] Phase 12 — continuous re-attestation and drift (081–087): schedules, runtime comparison,
  classification, v4.4 Signals, downstream enforcement, and approved recovery implemented.
- [x] Phase 13 — gateway and protocol integration (088–095): runtime-bound permits and receipts,
  most-restrictive admission, MCP/A2A/GitHub/CI/HTTP adapters, and bypass detection implemented.
- [x] Phase 14 — pilot appliance and technical demo (096–102): seven-role local lab, explicitly
  non-hardware demo, optional GCP reference, cloud/GPU fixtures, and modified-runtime flow added.
- [x] Phase 15 — conformance, adversarial, performance, and recovery (103–108): all required
  scenarios, cross-language vector, nine-operation benchmark, recovery suite, and privacy audit.
- [x] Phase 16 — API, SDKs, verifier, frontend, commercial packaging, and readiness (109–116):
  13-area local API, Python and TypeScript clients, eight-type standalone verifier, ten focused
  frontend routes, source-free paid-pilot offer, non-overclaiming readiness states, CLI release
  workflows, and release documentation implemented.
