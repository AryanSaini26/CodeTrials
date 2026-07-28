# CodeTrials v5.0 integration map

## Purpose

v5.0 adds an Operational Twin and predictive verification layer above a frozen v4.9
Transaction Plan. It explores a reviewed, finite or explicitly bounded model before execution,
then binds the resulting claim to the exact plan, model, properties, assumptions, participant
contracts, policy, authority, and environment. It does not replace the transaction coordinator,
policy engine, Action Permit, evidence store, signing system, or runtime.

## Capability audit

| Planned capability | Existing owner | Reuse path | Required extension | Duplicate / compatibility risk | Privacy boundary | Test owner |
| --- | --- | --- | --- | --- | --- | --- |
| Frozen agent transaction | `transactions.plans`, `transactions.intents` | Import canonical v4.9 plans and their hashes | Project bounded steps, dependencies, effects, resources, and approvals into the Twin IR | A second planner could change semantics after approval | Anonymous IDs, categories, hashes, and bounded values only | twin transaction-import tests |
| Participant behavior | `transactions.participants`, `transactions.effects` | Import capability manifests and side-effect contracts | Add reviewed participant state machines, nondeterministic outcomes, and limitations | A declared capability must not become trusted behavior | Participant category and contract hash only | participant and transition tests |
| Resource safety | `transactions.resources` | Reuse preconditions, reservations, leases, fencing, and conflict semantics | Represent resource versions, ownership, capacity, status, locks, and deployment state | Twin locks must not become runtime locks | Resource category, state category, and version hash | state and import tests |
| Transaction invariants | `transactions.invariants` | Translate compatible invariants into reviewed Twin properties | Add safety, bounded-liveness, ordering, authorization, and data-flow schemas | Unsupported invariants must stay visible and fail closed | Property category, expression, version, and hash | property compiler tests |
| Runtime execution | `transactions.coordinator`, `transactions.backends` | Keep v4.9 as the only execution coordinator | Add a pre-execution admission decision and runtime conformance projection | Verification must never execute or mutate a plan | Status, reason codes, hashes, and buckets | gate integration tests |
| Action Permits | `exchange.permits_v2`, transaction permit bindings | Add an optional Operational Envelope hash claim | Reject stale or mismatched envelopes at existing permit checks | A second permit type would split replay and authorization semantics | Existing source-free claims plus envelope hash | permit regression tests |
| Decision and transaction receipts | `exchange.receipts_v2`, `transactions.receipts` | Add envelope and conformance references to existing signed receipts | Verify exact binding without new signing primitives | Receipt success cannot override an inconclusive or stale result | Receipt hashes, statuses, reason codes | receipt and verifier tests |
| Runtime identity | `attestation.identity`, `attestation.integrations.runtime` | Bind an envelope to an attested runtime when configured | Invalidate admission on identity or reference-manifest drift | Fixture evidence must not be described as hardware attestation | Runtime/manifest hashes and provider category | gate/attestation tests |
| Signing and standalone proof | `exchange.signing`, `external_verify` | Reuse canonical signing and offline verification | Add typed verification, envelope, counterexample, and conformance payloads | New cryptography would create incompatible trust roots | Canonical source-free payloads only | certificate/verifier tests |
| Journal and trace | `transactions.journal`, `transactions.telemetry`, `trace` | Project journal and receipt events into modeled transitions | Add conformance records, unknown-transition handling, and calibration observations | Projected traces cannot replace the durable journal | Transition categories, hashes, timing/failure buckets | conformance tests |
| Policy and authority | `policy`, `exchange.policy_v2`, authority envelopes | Bind the approved versions and evaluate the strictest outcome | Add verification-gate decisions and invalidation reasons | Verification cannot grant authority or weaken policy | Authority/policy hashes and categories | gate and authority tests |
| Gateway admission | `gateway.enforcement`, `gateway.pipeline` | Supply a verified-envelope decision to the existing restrictive admission path | Add optional verification-required policy | The gateway must not treat bounded checking as universal proof | Decision, result type, hashes, limitations | gateway integration tests |
| Signals and incidents | `signals`, `incident` | Emit source-free staleness/divergence events and counterexample references | Add Twin reason codes and model-drift projections | Signals are not the model or journal source of truth | Anonymous IDs, severity, categories, hashes | drift/signal tests |
| Model imports | Transaction, OpenAPI, AsyncAPI, MCP, A2A, approved SQL/Kubernetes summaries | Generate review-required drafts | Normalize into bounded source-free IR | Generated drafts must never become approved automatically | No raw schema values, URLs, paths, repositories, or hostnames | importer tests |
| Explicit-state exploration | New `twin.exploration` owner | Deterministic traversal over approved IR | BFS, DFS, random bounded search, hashing, coverage, deadlocks, starvation | Exhaustion claims require complete reachable-state traversal | Counts and state hashes; private state stays contained | native explorer tests |
| Formal backends | New `twin.backends` adapters | Export reviewed IR and isolate pinned external processes | TLA+/PlusCal, TLC, Apalache, Alloy, Z3, experimental Maude | Backend availability/failure must produce unsupported/inconclusive | Source-free model text and normalized results | backend contract tests |
| Simulation and faults | New `twin.simulation`, reusing transaction chaos catalogs | Compare deterministic/stochastic scenarios with verification | Fault schedules, Monte Carlo, coverage guidance | Simulation must never emit a proof status | Aggregate buckets and scenario categories | simulation/fault tests |
| Counterexamples and suggestions | New `twin.counterexamples`, `twin.synthesis` | Preserve violating traces and preview plan changes | Minimize, explain, compare, suggest guards/approvals | Suggestions require human review and never auto-apply | State/transition categories and hashes only | counterexample/synthesis tests |
| APIs and SDKs | Existing FastAPI and Python/TypeScript SDK conventions | Add source-free Twin projections with shared golden vectors | Models, checks, counterexamples, envelopes, conformance, readiness | API responses cannot expose private model inputs | Public projection allowlist only | API/SDK/golden tests |
| Frontend | Existing Next.js source-free product app | Add focused Twin routes consuming API/demo projections | Model, exploration, counterexample, envelope, gate, conformance views | No formal logic or raw artifacts in the browser | Source-free banners and fixture labels required | frontend unit/route/Playwright tests |
| Commercial readiness | Existing technical/human evidence separation | Reuse private evidence loading and readiness states | Add verification assessment/pilot/gateway/SDK offers | No fabricated proof, customer, revenue, or production claim | Human evidence stays private and explicitly observed | readiness tests |

## Ownership rules

The frozen v4.9 Transaction Plan remains the execution-plan source of truth. The transaction
journal remains the runtime event source of truth. The Operational Twin is a reviewed predictive
model and the Verification Result describes only that model under declared bounds and assumptions.
External backends provide checking semantics but do not own CodeTrials policy, signing, admission,
or runtime state. The existing transaction coordinator alone performs effects.

## Compatibility rules

1. Existing v4.9 plans, permits, receipts, journals, APIs, and verification paths remain valid.
2. Twin bindings are optional unless an existing policy explicitly requires verification.
3. Imports produce drafts. A human must approve models and properties.
4. Unknown values, unmodeled outcomes, backend failure, timeout, disagreement, or stale bindings
   never become safe.
5. Simulation, fuzzing, runtime monitoring, and trace conformance never produce a proof claim.
6. Plan, model, property, participant-contract, policy, authority, assumption, bound, or material
   environment changes invalidate an envelope.
7. External mutations remain disabled by default and tests require no network.

## Source-free flow

`frozen plan + reviewed contracts + source-free snapshot → reviewed bounded model + properties +
assumptions → explorer/backend/simulator → normalized result → counterexample or guard suggestion
→ signed Operational Envelope → existing admission and permit checks → v4.9 execution → journal
projection → conformance and calibration`.

Public artifacts contain anonymous identifiers, categories, hashes, bounded abstract values,
counts, buckets, statuses, reason codes, limitations, signatures, and fixture/synthetic/sandbox/
modeled/observed labels. Raw source, prompts, completions, tool payloads, logs, paths, repository or
customer names, people, emails, URLs, hostnames, tokens, secrets, keys, database values, queue
messages, exact financial values, and infrastructure identifiers remain outside public artifacts.
