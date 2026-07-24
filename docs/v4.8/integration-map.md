# CodeTrials v4.8 integration map

## Purpose

v4.8 adds a verifiable runtime layer: it appraises declared build provenance and runtime evidence,
binds the resulting workload identity to existing CodeTrials authority, and requires that binding
for existing protected-action flows. It is not a new identity provider, policy engine, secret
manager, replay ledger, or hardware trust root.

## Ownership and reuse map

| Planned capability | Existing owner | Reuse path | Extension | Privacy boundary | Test owner |
| --- | --- | --- | --- | --- | --- |
| Passport and authority binding | `exchange.passport_v2`, `exchange.authority` | Verify existing signed Passport and authority envelope | Add runtime-manifest and workload-identity hashes as bindings | Hashes and status only | attestation identity tests |
| Action admission and permits | `exchange.admission_v2`, `exchange.permits_v2`, `gateway` | Extend permit context; preserve existing permit token and replay rules | Optional runtime-attestation expiry and receipt requirement | Action/resource hashes only | gateway integration tests |
| Decision receipts and proof | `exchange.receipts_v2`, `exchange.envelope`, `exchange.signing` | Reuse typed signed envelopes and existing signing providers | Add an Attested Execution Receipt payload type | No raw actions, inputs, outputs, or signatures | receipt tests |
| Signals and revocation | `signals`, `signals.events`, `gateway` | Emit source-free events into existing signal registry | Add runtime freshness, drift, and revocation event categories | Categories, buckets, and identifiers hashed | monitoring tests |
| Provenance and SBOM evidence | `skillchain.provenance`, `skillchain.sbom`, `gateway.attestation` | Normalize existing digest/provenance evidence where compatible | Add SLSA/in-toto appraisal projections, not a second evidence store | Digests and predicate categories only | provenance tests |
| Runtime policy | `runtime.policy`, `exchange.policy_v2`, `gateway.policy` | Compile an attestation-specific input into existing fail-closed decisions | No independent general-purpose policy language | Policy hash and reason codes only | verifier policy tests |
| Privacy and storage | `exchange.privacy`, `underwriting.privacy`, managed workspace patterns | Reuse source-free scanning and contained atomic workspace writes | Add attestation-specific sensitive-key rules and private evidence separation | Private evidence never copied to public artifacts | storage/privacy tests |
| APIs, SDKs, standalone verifier | `underwriting.api/sdk/verifier`, `external_verify` | Follow source-free local API and SDK facade contracts | Add attestation views and artifact-type verification dispatch | No raw evidence in public response | API/SDK tests |
| Dashboard and frontend | `dashboard`, `frontend`, v4.7 route conventions | Reuse source-free route/component practices | Add focused runtime-integrity views only | Hashes, categories, and reason codes | frontend tests |
| Commercial readiness | `underwriting.commercial/readiness`, `commercial` | Keep technical and observed-human evidence separate | Add runtime-attestation pilot offer metadata | No customer, revenue, or deployment claims | readiness tests |

## Compatibility rules

1. Existing Passport, permit, receipt, signal, and proof formats remain valid without runtime
   bindings. Runtime binding is additive and opt-in until a relying-party policy requires it.
2. Existing replay prevention, signer handling, trust bundles, and source-free guardrails are
   reused. v4.8 introduces no new cryptographic primitive or key authority.
3. Provider adapters operate offline against fixtures by default. A fixture or software-emulated
   result can never be labelled hardware-backed.
4. The attestation result is an appraisal of configured measurements and trust material. It does
   not assert absence of vulnerabilities, correctness of a model output, or security outside the
   declared measurement boundary.

## Data flow

`build provenance → Runtime Reference Manifest → provider evidence → reference/endorsement
appraisal → Runtime Attestation Result → existing Passport + authority → workload identity →
existing permit admission → Attested Execution Receipt → Signals-driven re-attestation`.

Every public edge emits only anonymous identifiers, digest hashes, categories, freshness buckets,
reason codes, and signed-envelope metadata. Private provider documents and secret values remain in
the local private workspace and are never copied to reports, APIs, static exports, or fixtures.
