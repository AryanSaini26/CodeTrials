# CodeTrials v5.0 progress

## Phase 0 — repository audit and verification architecture

- [x] 001 Audit existing state, transaction, invariant, simulation, trace, proof, and policy systems.
- [x] 002 Add the ownership, reuse, compatibility, privacy, and test integration map.
- [x] 003 Define the Operational Twin product vocabulary and boundaries.
- [x] 004 Document proof, exploration, bounded checking, simulation, runtime verification, and
  conformance claim boundaries.
- [x] 005 Define the concurrent-agent software-release north-star scenario.

## Remaining phases

## Phase 1 — Twin foundation and intermediate representation

- [x] 006 Add the `twin` CLI group and contained lifecycle commands.
- [x] 007 Add managed storage for configuration, private inputs, models, verification artifacts,
  conformance, calibration, reports, demos, and latest outputs.
- [x] 008 Add all nine offline-first configuration profiles with external mutation disabled.
- [x] 009 Define the declarative, versioned, bounded, deterministic, backend-neutral,
  source-free, reviewable Operational Twin IR.
- [x] 010 Implement all required finite and explicitly bounded IR type declarations.
- [x] 011 Add typed expression and transition-reference validation.
- [x] 012 Add the stable v5.0 reason-code registry.
- [x] 013 Add lifecycle, cleanup, containment, symlink, retention-boundary, and privacy tests.

## Phase 2 — Operational state model and snapshots

- [x] 014 Define State Variable v1 with typed values, provenance category, and version.
- [x] 015 Enforce finite and explicitly bounded state domains.
- [x] 016 Define complete source-free Resource State Model fields.
- [x] 017 Define complete bounded Environment State Model fields.
- [x] 018 Build deterministic source-free state snapshots.
- [x] 019 Add Lamport, parent, and observed-version causal snapshot metadata.
- [x] 020 Add non-permissive unknown and uncertainty representation.
- [x] 021 Add snapshot comparison for variables, resources, unknowns, and causal order.
- [x] 022 Add expiry, model-binding, and observed-version stale-snapshot detection.

## Phase 3 — Participant and transition modeling

- [x] 023 Define Participant State Machine v1 with bounded lifecycle states.
- [x] 024 Import v4.9 Participant Capability Manifests without upgrading trust.
- [x] 025 Import and bind v4.9 Side-Effect Contracts.
- [x] 026 Define complete Transition Contract v1 fields.
- [x] 027 Represent successful and failure outcomes nondeterministically.
- [x] 028 Add conservative concurrent transition composition and conflict analysis.
- [x] 029 Add explicit participant failure and recovery transitions.
- [x] 030 Add environment-interference transition composition.
- [x] 031 Add completeness reports that preserve unmodeled outcomes and limitations.

## Phase 4 — Model imports and extraction

- [x] 032 Import and hash-check frozen v4.9 Transaction Plans.
- [x] 033 Import resource preconditions, reservations, dependency order, approval, and retry
  constraints from plans.
- [x] 034 Add conservative source-free OpenAPI draft import.
- [x] 035 Add conservative source-free AsyncAPI draft import.
- [x] 036 Add untrusted MCP tool-model draft import.
- [x] 037 Add untrusted A2A task/capability draft import.
- [x] 038 Add approved SQL schema-summary import with all data values excluded.
- [x] 039 Add bounded Kubernetes/deployment fixture import.
- [x] 040 Add trace-derived transition drafts that cannot redefine approved models.

## Phase 5 — Property specification and Operational Envelope inputs

- [x] 041 Define Property Specification v1 and all required property categories.
- [x] 042 Add safety, authorization, idempotency, approval, ordering, consistency, data-flow, and
  ownership templates.
- [x] 043 Add bounded reconciliation, reservation, compensation, and approval liveness templates.
- [x] 044 Add ordering and bounded temporal templates.
- [x] 045 Add data-flow and confidentiality property support.
- [x] 046 Add segregation-of-duties properties.
- [x] 047 Add multi-agent authority-conservation properties.
- [x] 048 Define explicit, versioned, bounded assumptions.
- [x] 049 Add confirm-gated model and property review workflows.
- [x] 050 Add artifact-hash/version-bound approval records.

## Phase 6 — Abstraction and state-space management

- [x] 051 Implement reviewed abstraction domains and buckets.
- [x] 052 Add bounded integer and collection abstractions.
- [x] 053 Add deterministic identifier symmetry reduction.
- [x] 054 Add deterministic participant symmetry reduction.
- [x] 055 Add conservative read/write partial-order reduction.
- [x] 056 Add property-directed state projection.
- [x] 057 Add explicit abstraction fidelity and soundness-limit reporting.
- [x] 058 Add review-required refinement records that preserve prior history.
- [x] 059 Add conservative state/transition upper-bound estimation before verification.

## Phase 7 — Native explicit-state explorer

- [x] 060 Implement deterministic canonical state hashing.
- [x] 061 Implement breadth-first exploration with shortest-step counterexamples.
- [x] 062 Implement deterministic depth-first exploration.
- [x] 063 Implement seeded bounded-random exploration without proof claims.
- [x] 064 Add append-and-fsync visited-state persistence.
- [x] 065 Add transition evaluation and coverage.
- [x] 066 Add state property evaluation and concrete violation detection.
- [x] 067 Add non-terminal deadlock detection.
- [x] 068 Add bounded continuously-enabled starvation candidate detection.
- [x] 069 Distinguish complete finite exhaustion from bounded exploration.
- [x] 070 Generate source-free native counterexample traces.

## Phase 8 — Formal backend adapters

- [x] 071 Define availability, validation, compilation, limited execution, parsing, assumptions,
  completeness, and limitations backend operations.
- [x] 072 Add deterministic source-free TLA+ export.
- [x] 073 Add review-required PlusCal export.
- [x] 074 Add optional isolated TLC adapter.
- [x] 075 Add bounded Apalache adapter with explicit length/time/memory limits.
- [x] 076 Add bounded Alloy structural export and adapter.
- [x] 077 Add Z3 SMT-LIB constraint and bounded-path adapter.
- [x] 078 Add explicitly experimental optional Maude export/adapter.
- [x] 079 Add common backend-result normalization.
- [x] 080 Add fail-closed backend disagreement reporting.

## Phase 9 — Scenario, environment, and fault simulation

- [x] 081 Define Scenario v1 with bounds, seed, origin, and review state.
- [x] 082 Define all required Fault Model v1 categories.
- [x] 083 Add deterministic scheduled scenario execution.
- [x] 084 Add bounded environment-response models.
- [x] 085 Add explicit stochastic transition probabilities.
- [x] 086 Add seeded Monte Carlo simulation with sampled estimates only.
- [x] 087 Add coverage-guided scenario draft generation.
- [x] 088 Add ontology/policy-derived review-required scenario drafts.
- [x] 089 Add verification-versus-simulation comparison with distinct claims.

## Phase 10 — Counterexamples and guardrail synthesis

- [x] 090 Define complete source-free Counterexample Record v1.
- [x] 091 Add replay-safe minimization across steps, participants, faults, resources, and
  assumptions.
- [x] 092 Add deterministic model-relative causal explanations.
- [x] 093 Add deterministic counterexample comparison.
- [x] 094 Add all required review-required guard suggestion categories.
- [x] 095 Add approval-boundary synthesis for irreversible transition categories.
- [x] 096 Add optional bounded Z3 minimum-cardinality guard search.
- [x] 097 Add Transaction Plan patch preview that never mutates or freezes its source.
- [x] 098 Add explicit property-preservation recheck results for patch previews.

## Phase 11 — Verified Operational Envelopes and execution gates

- [x] 099 Define complete Verified Operational Envelope v1 bindings.
- [x] 100 Build deterministically normalized and signed Operational Envelopes.
- [x] 101 Add independent hash, signature, validity-window, and signer verification.
- [x] 102 Extend the existing Action Permit with an optional envelope hash binding.
- [x] 103 Add all six fail-closed verification-gate decisions.
- [x] 104 Invalidate envelopes on plan, property, model, participant, authority, or policy drift.
- [x] 105 Add optional attested runtime identity binding.
- [x] 106 Extend existing Decision Receipts with an optional envelope reference.

## Phase 12 — Runtime trace conformance and calibration

- [x] 107 Project existing transaction journals and receipts into source-free Runtime Traces.
- [x] 108 Detect all required modeled, alternative, unknown, missing, reordered, state, and
  property conformance outcomes.
- [x] 109 Add online monitors for explicitly selected runtime properties.
- [x] 110 Add signed, independently verifiable Conformance Records.
- [x] 111 Add all six divergence severity statuses.
- [x] 112 Add observed transition-frequency calibration.
- [x] 113 Add observed latency and failure-distribution calibration.
- [x] 114 Block automatic removal or weakening of approved properties.
- [x] 115 Emit model drift through the existing Signals event system.
- [x] 116 Add confirm-gated approved model-update records.

## Phase 13 — Multi-agent, information-flow, and adversarial verification

- [x] 117 Compose multiple frozen Transaction Plans without mutating ownership.
- [x] 118 Add deterministic bounded cross-plan interleaving exploration.
- [x] 119 Add delegated-authority conservation checking.
- [x] 120 Add shared-resource conflict verification.
- [x] 121 Add circular delegation detection.
- [x] 122 Add all seven required information-flow labels.
- [x] 123 Add conservative source-to-sink propagation analysis.
- [x] 124 Add bounded noninterference checks over representable finite executions.
- [x] 125 Report explicit covert, side-channel, and unmodeled-flow limitations.

## Phase 14 — CI, regression, conformance, and adversarial suites

- [x] 126 Trigger verification regression on all six required binding categories.
- [x] 127 Generate portable GitHub Check and CI artifacts with minimal permissions.
- [x] 128 Add all 12 required conformance scenarios.
- [x] 129 Add all 12 required fail-closed adversarial scenarios.
- [x] 130 Add Python, TypeScript, and standalone-verifier golden vectors.
- [x] 131 Measure all eight required performance operations as observations.
- [x] 132 Add fail-closed reliability and recovery suites.
- [x] 133 Add comprehensive recursive source-free privacy tests.

## Phase 15 — API, SDKs, verifier, frontend, pilot, readiness, and release

- [x] 134 Add all 17 required local Twin API areas and dashboard registration.
- [x] 135 Add the local/no-network Python `TwinClient`.
- [x] 136 Add the TypeScript `TwinClient` with shared area and golden-vector semantics.
- [x] 137 Extend standalone verification across all seven required Twin artifact families.
- [x] 138 Add all 12 focused Operational Twin frontend views.
- [x] 139 Add the ten-component, external-mutation-disabled v5.0 pilot appliance.
- [x] 140 Package the source-free technical paid-verification-pilot offer.
- [x] 141 Add 43 technical checks, private human-commercial evidence, and all readiness states.
- [x] 142 Complete fixtures, commands, release documentation, and configured quality gates.

## Milestone state

All 142 v5.0 tickets are technically implemented. Commercial status remains `fixture_research`
until human-entered evidence supports a later state. The v5.1 hard stop is active: only paying-pilot
requirements, formal-backend compatibility corrections, observed model-fidelity issues, security
or correctness defects, and pilot-required performance improvements are in scope.
