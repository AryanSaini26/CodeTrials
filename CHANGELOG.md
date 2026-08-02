# Changelog

## Unreleased

### Verifiable Agent Memory + Causal Context Integrity Fabric (v5.1)

- Added the v5.1 repository audit, ownership/reuse integration map, product RFC, implementation
  plan, formal memory-security honesty and privacy boundary, and deterministic poisoned coding-agent
  memory north-star scenario. The architecture introduces no memory database, RAG platform, policy
  engine, signing system, transaction runtime, formal verifier, Signals bus, incident system, or
  agent framework; it extends existing CodeTrials owners through source-free bindings.
- Added the `memory` CLI foundation with a contained `.codetrials/memory` workspace, nine
  offline-first profiles, a complete stable reason-code registry, source-free artifact enforcement,
  traversal and symlink protection, diagnostics, idempotent initialization, retention settings, and
  confirm-gated complete deletion.
- Added signed Memory Object v1 artifacts with deterministic serialization and IDs, controlled
  memory/source/authority/influence/lifecycle vocabularies, anonymous tenant/scope/subject and
  identity-evidence bindings, sensitivity and purpose restrictions, validity and retention records,
  lifecycle invariants, fixture/Ed25519 offline verification, and `memory object verify`.
- Added signed Origin Record v1 bindings to existing identity-evidence hashes, the complete
  source-channel vocabulary, an append-only hash-chained Memory Event Ledger, source-free provenance
  graphs and completeness appraisal, W3C PROV/OpenLineage-shaped projections, signed offline-
  verifiable Memory Provenance Bundles, and `memory provenance graph`.
- Added a deterministic memory-authority lattice and minimum-dependency propagation, separate
  storage/influence permissions, origin-preserving summary/echo/copy derivations, trusted-tool echo
  detection, independent corroboration and Sybil grouping, controlled approver-specific elevation,
  and signed offline-verifiable Authority Transition Records.
- Added bitemporal validity and supersession bindings, authority-preserving supersession rules,
  explicit unresolved contradiction sets that similarity/last-write-wins cannot resolve, current/
  historical/as-of appraisal, memory-type freshness policies, source-free conflict explanations,
  signed Temporal Appraisal Records, and `memory temporal evaluate`.
- Added Lamport clocks and canonical version vectors on memory events, causal dependencies and
  concurrent-write detection, deterministic metadata-only merges, explicit authoritative conflicts
  instead of last-write-wins, monotonic policy/revocation state, replication checkpoints, and signed
  offline-verifiable Causal Consistency Records.
- Added source-free Memory Write Request v1, deterministic channel normalization with advisory-only
  model classification, pre-admission authority/influence/privacy policy, quarantine, exact and
  near-duplicate handling, contradiction/supersession ordering, explicit review for policy,
  authorization, and high-impact procedures, signed Write Receipts, and `memory write evaluate`.
- Added Memory Retrieval Request v1, authority-neutral exact/vector/keyword/graph/temporal/causal
  candidate adapters, deterministic tenant/scope/purpose/authority/influence/temporal/conflict/
  sensitivity filtering, least-context minimization, private exclusion explanations, signed
  source-free Context Pack v1 artifacts, and `memory context verify`.
- Added Memory Transaction v1 snapshot/read/write/CAS/precondition projections over the existing
  v4.9 durable journal, explicit atomic/conditional/best-effort backend guarantees, signed
  transaction receipts, expiring/revocable shared-memory grants, authority-narrowed delegation,
  provenance-preserving multi-agent consolidation, and signed sharing receipts.
- Added all twelve source-free memory-security event categories, deterministic direct/environment/
  sleeper/pre-extracted-multimodal poisoning and extraction detectors, explicit slow-drift
  thresholds, cross-memory causal attack reconstruction, existing-Signals projections, signed
  offline-verifiable Memory Security Event Bundles, and privacy-safe monitoring fixtures.
- Added declared-dependency descendant and influence analysis across memories, Context Packs,
  Transaction Plans, Operational Envelopes, Action Permits, decisions, and executions; recursive
  quarantine and authorization invalidation; Memory Repair Plan v1; selective rollback precision;
  counterfactual context replay; verified seven-target forgetting; and signed Repair/Deletion
  Records that never retain private content.
- Added a provider-neutral memory backend contract and honest compatibility matrix; fixture/reference
  adapters for OpenAI Agents SDK sessions, experimental OpenAI Sandbox Memory separation,
  LangGraph, Letta, Mem0, Zep/Graphiti, Redis, PostgreSQL, generic vector stores, and contained
  filesystem/Markdown memory; plus experimental hash-only SAIHM draft-00 import/export that is
  explicitly not presented as an IETF standard.
- Added Memory Influence Record/Receipt v1, Context Pack and memory-policy bindings on frozen
  Transaction Plans and Operational Envelopes, fail-closed approval invalidation after material
  context changes, five critical review-required Twin memory properties, optional v4.8 workload
  identity bindings, and optional memory evidence on existing Action Permits, Decision Receipts, and
  Attested Execution Receipts.
- Added the seven-stage memory lifecycle benchmark; complete poisoning, extraction/privacy, repair,
  adversarial, and recovery catalogs; honest utility/performance buckets; Python, Node/TypeScript-
  compatible, and standalone-verifier golden-vector checks; fail-closed recovery conformance; and
  recursive privacy/tamper tests.
- Added the complete v5.1 product surface: eighteen local Memory Integrity API areas, Python and
  TypeScript clients, eleven portable artifact types in the standalone verifier, dashboard and
  thirteen focused frontend views, a deterministic eleven-component pilot appliance, the exact
  composable write/retrieval/context/influence/impact/repair/forgetting CLI workflow, lifecycle and
  conformance entry points, honest technical/commercial readiness, paid-pilot packaging, fixtures,
  privacy/security/limitations/migration documentation, and final cross-surface release checks.

### Agent Operational Digital Twin + Formal Verification Engine (v5.0)

- Added the v5.0 repository audit, ownership/reuse integration map, Operational Twin product RFC,
  formal-verification honesty boundary, implementation plan, and concurrent-agent software-release
  north-star scenario. The architecture reuses frozen v4.9 plans, participant contracts,
  transaction journals/receipts, Action Permits, attestation, signing, Signals, APIs, SDKs, and
  frontend surfaces without creating duplicate execution, policy, permit, evidence, or signing
  systems.
- Added the `twin` CLI and contained atomic workspace, nine offline-first profiles, stable reason
  codes, machine-readable proof/privacy boundaries, strict source-free artifact enforcement, and
  confirm-gated cleanup. Added Operational Twin IR v1 with deterministic serialization, all
  required finite/bounded domain types, typed expressions, transition validation, and mandatory
  review state.
- Added State Variable v1, complete Resource and Environment State models, explicitly
  non-permissive unknown/uncertain values, deterministic source-free snapshots, Lamport and
  version-hash causal metadata, snapshot comparison, and expiry/model/version staleness detection.
- Added Participant State Machine v1 and trust-preserving imports for v4.9 Participant Capability
  Manifests and Side-Effect Contracts. Added complete Transition Contract v1, nondeterministic
  success/failure outcomes, conservative read/write concurrency composition, participant
  failure/recovery and environment-interference modeling, and visible completeness gaps.
- Added review-required, source-free model imports for hash-checked frozen v4.9 Transaction Plans,
  plan safety constraints, OpenAPI, AsyncAPI, MCP, A2A, approved SQL summaries, Kubernetes
  fixtures, and trace-derived transition suggestions. Generated and observed drafts cannot
  silently approve or redefine an Operational Twin.
- Added Property Specification v1 with every required safety, temporal, authorization,
  consistency, transaction, data-flow, and reliability category; explicit bounded assumptions;
  the `safe-software-release` template profile; deterministic compilation/validation; and
  hash/version-bound human model/property approval records.
- Added bounded integer/collection abstractions, identifier and participant symmetry
  canonicalization, conservative partial-order reduction, state projection, explicit fidelity and
  soundness-limit reporting, history-preserving review-required refinement, and preflight
  state-space upper-bound estimation that is never presented as verification.
- Added the native explicit-state backend with deterministic state hashing, BFS, DFS, seeded
  bounded-random exploration, persisted visited states, transition coverage, property evaluation,
  deadlock and bounded-starvation detection, and concrete source-free counterexample traces.
  Complete finite exhaustion is explicitly distinguished from a no-counterexample-within-bound
  result.
- Added the formal-backend contract, deterministic TLA+/PlusCal, Alloy, SMT-LIB, and experimental
  Maude exports, plus optional isolated TLC, Apalache, Alloy, Z3, and Maude adapters with wall-clock
  and memory limits. Results normalize proof/bounded/counterexample/failure semantics, and any
  backend disagreement requires review.
- Added Scenario v1, all required fault categories, deterministic schedules, bounded environment
  responses, explicit transition probabilities, seeded Monte Carlo estimates, coverage-guided and
  ontology/policy-derived review-required drafts, and verification-versus-simulation comparisons
  that never describe simulation as proof.
- Added Counterexample Record v1, replay-safe minimization, model-relative causal explanation and
  comparison, all required review-gated guardrail suggestions, approval-boundary synthesis, and
  optional bounded Z3 minimum-cardinality search. Added Transaction Plan patch previews that never
  mutate their source and require an explicit bounded property-preservation recheck.
- Added signed Verified Operational Envelope v1 with exact model, snapshot, property, assumption,
  bound, plan, participant, authority, policy, backend-result, guard, approval, runtime-identity,
  expiry, and limitation bindings. Added independent verification, drift invalidation, all six
  fail-closed execution-gate decisions, and optional envelope references on the existing Action
  Permit and Decision Receipt types.
- Added source-free transaction journal/receipt trace projection, complete trace-to-model
  conformance classifications, selected-property online monitoring, signed Conformance Records,
  and six divergence severities. Added observational transition, latency, and failure calibration,
  existing-Signals drift projection, property-weakening prevention, and confirm-gated model-update
  approval.
- Added immutable multi-plan composition, deterministic bounded interleavings, delegated-authority
  conservation, circular-delegation detection, and shared-resource conflict verification. Added all
  seven information-flow labels, conservative source-to-sink propagation, bounded noninterference,
  and explicit limitations for covert, side-channel, and unmodeled flows.
- Added exact verification-regression triggers, portable GitHub Check/CI artifacts, all required
  conformance and fail-closed adversarial scenarios, Python/TypeScript/standalone golden vectors,
  eight informational performance measurements, fail-closed recovery scenarios, and comprehensive
  recursive source-free artifact privacy auditing.
- Added the complete v5.0 product surface: all 17 local Twin API areas, Python and TypeScript
  clients with shared semantics/golden evidence, seven portable standalone-verifier artifact
  families, 12 focused frontend views, dashboard API registration, and deterministic frozen-plan,
  state, trace, simulation, and unsafe-interleaving fixtures.
- Added model compilation plus executable native/optional-Apalache checks, simulation, demo,
  counterexample, guard, plan-preview, envelope, gate, conformance, calibration, and assurance
  suite CLI workflows. Added the ten-component external-mutation-disabled pilot appliance and the
  source-free first paid verification-pilot offer.
- Added 43 required technical readiness checks and human-commercial evidence states that never
  infer interviews, payment, deployment, purchase decisions, or revenue. Added v5.0 API/SDK,
  pilot, release, architecture, README, and hard-stop documentation.

### Verifiable Agent Transactions + Durable Commit/Compensation Runtime (v4.9)

- Added the v4.9 transaction architecture audit, ownership and reuse integration map, product RFC,
  honest per-effect guarantee model, immutable-plan boundary, source-free privacy contract, and
  partial-release reconciliation/compensation/manual-recovery north-star scenario.
- Added the contained `transactions` CLI and workspace foundation, offline-first profiles,
  fail-closed transaction/step state machines, stable reason codes, source-free artifact checks,
  atomic writes, confirm-gated cleanup, and managed-path/symlink enforcement.
- Added Transaction Intent v1 and deterministic Transaction Plan v1 compilation with existing
  authority/Passport bindings, graph and safety validation, canonical signing/freezing, bounded
  branches/retries, semantic comparison, and approval-invalidating supersession.
- Added Side-Effect Contract v1, deterministic conservative effect and guarantee classification,
  Participant Capability Manifests, fail-closed registry/compatibility checks, untrusted
  declaration discovery, fixture conformance, health checks, and source-free participant reports.
- Added source-free resource identities and all required precondition kinds, reservation
  lifecycles, bounded lease renewal, monotonic fencing tokens, stale-coordinator rejection,
  concurrent reservation conflicts, wait-graph deadlock detection, and CLI capture/reserve flows.
- Added the append-and-fsync durable Transaction Journal with exclusive writers, sequence and
  hash-chain integrity, snapshots, LLM-free deterministic replay, crash recovery, non-destructive
  compaction proofs, corruption inspection, and source-free JSONL privacy enforcement.
- Added complete-operation Idempotency Fingerprints, participant inbox deduplication,
  transactional outbox delivery states, verified cached effect results, retention/expiry,
  same-operation payload-mismatch blocking, and conformance-backed honest guarantee selection.
- Added typed participant prepare/commit/abort protocols, expiring prepare tokens, deterministic
  coordinator execution, dependency and safe-parallel commit batches, irreversible-last human
  barriers, partial-commit detection, and fail-closed transaction finalization.
- Added Compensation Contract v1, dependency-aware saga compilation/execution, deterministic
  compensation idempotency, partial/expired/approval failure handling, residual-state checks,
  signed Compensation Receipts, and source-free manual-recovery packages for irreversible effects.
- Added Transaction Invariant v1 compilation and lifecycle evaluation, source-free transaction
  budgets, and signed, scoped, expiring, plan-bound approval gates for irreversible actions.
- Added participant probes and conservative unknown-effect reconciliation, unsafe-retry blocking,
  deterministic repair plans, signed Reconciliation Records, and operator resolution workflows.
- Added authority-narrowed multi-agent delegation, bounded sub-transactions, five explicit join
  modes, nested compensation, conflict detection, and signed combined child-receipt chains.
- Added optional MCP/A2A transaction extensions and fixture-first HTTP, GitHub, CI, deployment,
  SQL, object-store, and messaging participant adapters with explicit transaction safeguards.
- Added the durable-backend ownership contract, native fixture execution, Temporal/Restate/DBOS
  mappings, Serverless Workflow projections, and source-free CloudEvents and lifecycle spans.
- Added optional transaction- and runtime-bound Action Permit claims, signed step/prepare/commit
  and outcome receipts, offline verification, and bundle truncation/substitution detection.
- Added ten transaction fault points, 14 chaos and 11 adversarial scenarios, nine conformance
  suites, cross-language golden vectors, primitive benchmarks, and recovery/privacy assertions.
- Added the complete v4.9 product surface: 14 local API areas, Python and TypeScript clients,
  standalone verification for transaction artifacts, 12 frontend routes, a contained pilot
  appliance, five lifecycle demos, technical/commercial readiness, fixtures, and release docs.

### Verifiable Agent Runtime + Attested Execution Receipts (v4.8)

- Added the v4.8 runtime-attestation integration map, RATS-aligned product RFC, explicit
  source-free trust boundary, north-star modified-runtime demo, migration note, and ticket
  progress record.
- Added the fail-closed v4.8 feature gate so runtime-attestation work must map to an approved
  runtime-assurance dimension and a real pilot blocker; unrelated work is deferred by scope.
- Added the v4.8 `attestation` CLI foundation, contained atomic workspace, offline-first provider
  profiles, stable reason codes, source-free privacy checks, and confirm-gated cleanup.
- Added content-addressed artifact identities and fail-closed SLSA v1, in-toto 1.2, OCI manifest,
  and SBOM appraisal with signed source-free provenance-chain results.
- Added signed Runtime Reference Manifest v1 generation with model/tool/configuration/policy,
  Passport, authority, platform, TCB, validity, and deterministic drift bindings.
- Added versioned reference values and endorsements with explicit local trust registries, lifecycle
  and conflict handling, experimental CoRIM projection, and signed appraisal bundles.
- Added a provider-neutral evidence interface with deterministic fixture, explicitly software-only,
  and generic TPM quote adapters plus capability reporting and offline golden vectors.
- Added offline-verification adapters for AWS Nitro, Google Cloud Attestation, Azure Attestation,
  SPIFFE/SPIRE, NVIDIA GPU, and Confidential Containers/Trustee with a published compatibility
  matrix and no live cloud dependency.
- Added signed composite runtime evidence with nested-attester validation, contextual component
  completeness, shared nonce/freshness enforcement, and deterministic weakest-link appraisal.
- Added deterministic Appraisal Policy v1 compilation, fail-closed evidence and relying-party
  appraisal, no-downgrade negotiation, signed Runtime Attestation Results, and explanations.
- Added signed attested workload identities with ephemeral workload keys, manifest/Passport/Agent
  Card/authority binding, rotation, suspension/revocation, audiences, and anti-reuse enforcement.
- Added dry-run-first attestation-gated secret release, provider-neutral stores, sealed configuration
  bindings, short-lived leases, drift revocation, and signed value-free release receipts.
- Added native signed Attested Execution Receipts for tool, model, and delegation actions with
  workflow chaining, existing-ledger replay protection, substitution checks, offline verification,
  and explicitly experimental inference/tool-call projections.
- Added scheduled continuous re-attestation, complete runtime drift comparison/classification,
  v4.4 Signal events, identity/permit/secret enforcement, and approved-update recovery workflows.
- Added runtime-bound v4.3 Action Permits and Decision Receipts, additive attested admission, and
  shared fail-closed enforcement for MCP, A2A, GitHub/CI runners, and HTTP sidecars.
- Added a seven-role deterministic non-hardware attestation lab, modified-runtime blocking demo,
  optional GCP Confidential VM Terraform, and offline AWS, Azure, and GPU fixtures and guides.
- Added complete v4.8 conformance, adversarial, recovery, privacy, and performance suites plus a
  Python/TypeScript/standalone-verifier cross-language runtime-binding golden vector.
- Added the final v4.8 release surface: a 13-area local attestation API, matching Python and
  TypeScript clients, eight native standalone-verifier artifact types, operational evidence,
  gateway, receipt, re-attestation, drift, demo, conformance, and readiness CLI workflows, ten
  focused frontend routes, a source-free paid-pilot offer, and commercial-proof-safe readiness.

### Agent Risk Intelligence Network + Underwriting Evidence Exchange (v4.7)

- Added the v4.7 underwriting foundation with regulated-activity boundary enforcement,
  source-free public-artifact privacy scanning, private commercial-evidence loading, commercial
  state gates, feature-scope gates, reason codes, and boundary/progress documentation.
- Added the v4.7 source-free capability audit, integration map, product RFC, north-star demo
  workflow, and deterministic demo package writer for the Agent Risk Intelligence Network.
- Added the v4.7 `underwriting` CLI foundation, managed local workspace layout, configuration
  profiles, lifecycle safety checks, retention/deletion helpers, readiness preview, and expanded
  underwriting reason-code registry.
- Added Agent Risk Submission v1 with source-free bindings, intake normalization, completeness
  checks, submission comparison, TrustOps/AuditOps import projections, and origin/integrity
  attestations that do not certify truth or insurability.
- Added source-free underwriting exposure profiles, dependency inventory and criticality
  classification, Exposure Graph projection hashes, exposure-change detection, and signed exposure
  records bound to scope and evidence hashes.
- Added v4.7 incident and near-miss intelligence with a versioned agent-incident taxonomy,
  incident-forensics normalization, private-loss bucket handling, contribution confidence boundaries,
  and signed source-free incident-history profiles.
- Added source-free underwriting evidence adapters, evidence-quality scoring, graph relationships,
  conflict detection, evidence-request generation, and signed Underwriting Evidence Packages.
- Added insurer-controlled appetite profiles, deterministic appetite compilation, ordered
  risk-selection evaluation, external human underwriter decision recording, and signed Underwriting
  Evidence Records.
- Added risk-control conditions, Continuous Assurance Contract condition projections, v4.4 signal
  normalization, covenant evaluation statuses, impact recommendations, and signed Covenant Change
  Receipts.
- Added source-free portfolio inventory, concentration analysis, accumulation scenarios,
  portfolio comparisons, and signed Portfolio Risk Records with non-actuarial/non-capital-model
  boundaries.
- Added renewal comparisons, material/stale evidence requests, claims and incident evidence
  timelines, factual causation support boundaries, and signed Claims Evidence Packages.
- Added the opt-in v4.7 risk data network with contribution consent, exact outbound-field previews,
  deidentification, cohort privacy thresholds, contribution provenance/signing, withdrawal records,
  and aggregate benchmark reports.
- Added v4.7 partner workspace primitives with role-scoped review queues, strict
  participant/portfolio isolation verdicts, workflow assignments, dashboard summaries, source-free
  collaboration records, and bucketed performance metrics without fabricated improvement claims.
- Added v4.7 conformance, adversarial, reliability, recovery, and privacy scenario catalogs with a
  deterministic source-free runner, reliability metrics, recovery expectations, and inline
  privacy-boundary checks.
- Added the v4.7 release surface with a source-free local API, Python SDK facade, offline
  underwriting verifier dispatch, focused frontend routes, commercial pilot package metadata, and
  expanded readiness checks.
- Added the v4.7 TypeScript UnderwritingClient for source-free local API access and public artifact
  payload verification.

### Agent Assurance AuditOps + Continuous Technical Testing (v4.6)

- Added the v4.6 AuditOps integration map, product RFC, architecture, audit-boundary,
  engagement-model, capability-scoping, test-plan, technical-testing-record, reviewer,
  evidence-sampling, remediation, recurring-testing, partner-workspace, buyer-verification,
  underwriting-export, threat-model, privacy, commercial, pilot, demo, limitation, migration, and
  implementation docs.
- Added `codetrials auditops init|status|doctor|reasons|privacy-check|clean|authority`,
  `codetrials auditops readiness preview`, and `codetrials v4.6 readiness` for a managed local
  `.codetrials/auditops/` workspace and source-free readiness reports.
- Added v4.6 AuditOps reason codes, status vocabularies, commercial evidence gates, feature-scope
  gating, authority-boundary enforcement, public-artifact privacy scanning, safe path containment,
  private-workspace git exclusion, and explicit cleanup confirmation.
- Added source-free AuditOps engagement creation, capability scoping, scope completeness/risk
  assessment, fixture/dev signed scope records, TrustOps-backed public-readiness controls,
  applicability evaluation, a coding-agent capability fixture, and the
  `auditops engagement|capabilities|applicability` CLI workflow.
- Added informational AuditOps framework profiles for public agent readiness, AIUC-1 readiness,
  OWASP Agentic, NIST AI RMF, CSA AI Controls, MCP authorization, and A2A delegation mappings plus
  `auditops framework install|diff|affected-tests|affected-records|migration-plan`.
- Added deterministic AuditOps technical test-plan compilation, dependency/coverage analysis,
  explicit `--confirm` human approval, and `auditops plan compile|approve`.
- Added fixture-mode controlled AuditOps execution with no-network provenance, normalized testing
  results, integrity proof hashes, and `auditops execute run`.
- Added AuditOps evidence sampling, reviewer rosters, independence checks, signed reviewer
  judgments, and `auditops review sample|assign|judge`.
- Added source-free AuditOps findings, signed exception approval, remediation planning,
  remediation-evidence verification, material-risk signals, and
  `auditops finding|exception|remediation` commands.
- Added AuditOps targeted re-testing, before/after execution comparison, quarterly and annual
  cycle artifacts, expiration checks, and `auditops retest|cycle` commands.
- Added signed AuditOps Technical Testing Records, offline verification, buyer-facing summaries,
  TrustOps/Trust Center publication projections, and `auditops record` commands.
- Added source-free AuditOps partner workspaces, tenant-isolation verdicts, enterprise portfolio
  views, buyer verification requests, and non-fabricated partner performance metrics.
- Added source-free underwriting-ready technical-facts exports with insurance-boundary statements,
  agent exposure profiles, control-effectiveness facts, incident/near-miss exports, and signed
  evidence packages.
- Added AuditOps conformance, adversarial, performance, and recovery fixture catalogs for
  source-free continuous technical testing validation.
- Added AuditOps local API, Python and TypeScript SDK surfaces, focused dashboard projection,
  commercial pilot packages, and standalone verifier support for v4.6 artifacts.
- Added commercial and security documentation for Agent Readiness Assessments, AuditOps vendor and
  auditor workspaces, enterprise continuous testing, evidence boundaries, test-environment isolation,
  reviewer access, and audit-data deletion while preserving the “technical testing only” boundary.

### Agent TrustOps + Enterprise Security Review Exchange (v4.5)

- Added the v4.5 TrustOps integration map, product RFC, architecture, privacy boundary, requirement,
  evidence graph, answer engine, trust-center, buyer-room, freshness, framework-versioning,
  commercial, pilot, demo, limitations, migration, standards-mapping, and offer docs.
- Added the initial `codetrials trustops init|status|doctor|reasons|privacy-check|clean` and
  `codetrials trustops readiness preview` surface with a managed local `.codetrials/trustops/`
  workspace, strict source-free public artifacts, private workspace git exclusion, safe path
  containment, and explicit cleanup confirmation.
- Added v4.5 TrustOps reason codes, answer-support statuses, a source-free privacy guard, a
  commercial evidence gate with fixture/observed/design-partner/paid-pilot/proven modes, and a
  feature-freeze mapping guard that defers unmapped work.
- Added `codetrials v4.5 readiness` reports that separate technical completion from observed
  commercial proof; technical checks can pass while readiness remains `fixture_research`.
- Added source-free review flow primitives for question intake, agent-security requirement
  registries, framework update impact, evidence graphs, answer support evaluation, signed Answer
  Evidence Records, buyer verification receipts, trust-center exports, and v4.4-style freshness
  attenuation that can only preserve or worsen answer status.
- Added review reuse/comparison, JSON/CSV/Markdown/DOCX/XLSX/ZIP source-free package exports,
  TrustOps conformance and adversarial scenarios, local FastAPI/dashboard/SDK helpers, and a
  deterministic `codetrials trustops demo` flow.

### Commercial Proof + First Paid Continuous Assurance Pilot (v4.4.1)

- Added the v4.4.1 commercial proof integration map, Commercial Proof RFC, and progress ledger for
  a strict commercial-validation sprint that reuses the existing Commercial Proof, Launch, Market,
  Assessment, Exchange, Signals, Pilot Appliance, privacy, and readiness systems instead of adding a
  parallel product subsystem.
- Added `codetrials commercial proof-sprint init|status|doctor|transition` with a source-free
  commercial readiness state machine that refuses to advance human commercial states from technical
  checks alone.
- Added `codetrials commercial feature-freeze template|check` so proposed product work is blocked
  unless an anonymous qualified account records the blocked pilot step, contract-value hypothesis
  band, workaround, platform gap, security effect, and explicit approval.
- Added `codetrials commercial production-pilot ...` hardening commands for release notes,
  checksum manifests, clean-machine validation planning, production signer checks, deployment
  security checks, backup/deletion planning, and independent security-review scope.
- Added production signing boundaries that refuse development, fixture, and shared-secret signers in
  production-pilot mode plus a mocked Google Cloud KMS managed-signing reference with public-key
  retrieval, key-version pinning, health check, and offline verification.
- Added v4.4.1 production-pilot security, customer-data boundary, key-management, and pilot-deletion
  runbook documentation.
- Added `codetrials commercial public-trust ...` for the narrow v4.4.1 public message, vendor and
  enterprise landing paths, the free Agent Trust Readiness Check, a source-free public sample
  evidence package, a three-minute demo script, and privacy-preserving public analytics.
- Added public-trust docs for the landing paths, readiness check, sample evidence package, and demo
  recording flow while preserving the private commercial-data boundary and avoiding fabricated
  customer, revenue, production, or compliance claims.
- Added `codetrials commercial offer ...` for the paid Agent Trust Readiness Assessment package,
  strict one-vendor/one-enterprise design-partner pilot package, paid-pilot qualification checks,
  pricing/concession rules, legal-review templates, and complete Phase 4 offer package generation.
- Added commercial docs for the assessment, design-partner pilot, qualification, pricing/concession
  rules, and human-legal-review template workflow.
- Added `codetrials commercial founder-pipeline ...` for the private target-list schema, empty CSV
  template, v4.4.1 founder pipeline stages, source-free pipeline summaries, hygiene checks, weekly
  reporting template, and founder-pipeline pack generation.
- Added private founder-pipeline documentation that keeps real targets, warm-introduction maps,
  call notes, proposals, contract status, and feedback under `.codetrials/commercial/private/`.
- Added `codetrials commercial founder-outreach ...` for vendor, enterprise, and partner messaging,
  a five-touch founder-led sequence, a human-only execution checklist, and outreach pack generation.
- Added founder-led outreach docs that make manual personalization and real outcome recording
  Aryan-owned, with no automated sending or fabricated pipeline evidence.
- Added `codetrials commercial discovery ...` for v4.4.1 vendor and enterprise discovery guides,
  source-free discovery scorecards, qualified-interview checklists, Market Gate A evaluation, and a
  discovery pack.
- Added sales and company docs for vendor discovery, enterprise discovery, qualification scoring,
  and commercial decision gates while keeping real interview notes private.
- Added `codetrials commercial design-partner ...` for paid design-partner pair selection,
  technical scoping, proposal/review/commitment checklists, Market Gate B evaluation, and a
  design-partner close pack.
- Added paid design-partner selection and pilot-close docs that keep real proposal, review, payment,
  and commitment evidence private and human-owned.
- Added `codetrials commercial pilot-onboarding ...` for source-free bilateral pilot provisioning,
  onboarding doctor checks, vendor/enterprise onboarding measurement templates, measurement
  evaluation, and pilot-onboarding pack generation.
- Added pilot provisioning/onboarding docs that reuse the existing pilot appliance and assessment
  stores without live connections, container starts, or customer-data collection.
- Added `codetrials commercial pilot-execution ...` for trusted-baseline checks, degradation and
  enforcement scenario plans, monitoring-period metrics, weekly pilot report validation, executive
  readout templates, and pilot-execution pack generation.
- Added continuous-assurance pilot execution docs that distinguish observed facts,
  customer-supplied facts, fixture results, targets, hypotheses, unknowns, and limitations.
- Added `codetrials commercial annual-conversion ...` for annual option scaffolding, private
  contract-tracker templates, written-permission case-study templates, Market Gate C evaluation, and
  annual-conversion pack generation.
- Added annual-conversion docs and Gate C commands while keeping annual contracts, references,
  purchase decisions, and customer-specific terms human-owned and private.
- Added `codetrials commercial repeatability ...` for repeatable-playbook templates/checks,
  customers two-and-three checklists, customer-specific work measurement, channel-partnership
  checklists, bootstrap-versus-raise framing, labelled CAD one-million ARR planning scenarios, and
  repeatability pack generation.
- Added repeatability and million-ARR planning docs that treat scale as evidence-dependent and keep
  customers, channel partnerships, funding decisions, and real economics human-owned.
- Added `codetrials commercial proof-sprint validation-failure-template|validation-failure-check`
  plus `codetrials v4.4.1 readiness`, producing source-free JSON/Markdown/HTML readiness reports
  that separate technical completion from human commercial proof and enforce the post-readiness hard
  stop.
- Added the remaining v4.4.1 company, sales, commercial, and readiness docs plus an explicit
  `.codetrials/commercial/private/` ignore rule for private field evidence.

### Continuous Agent Assurance Signals + Trust Event Exchange (v4.4)

- Added **CodeTrials Signals** (`codetrials signals`): continuous, evidence-backed trust updates for
  *admitted* AI agents. When an agent's identity, authority, evidence, capabilities, tool posture, or
  security status changes after admission, a vendor emits one signed, standards-aligned trust-status
  event and every enterprise relying party independently verifies it and applies its **own** local
  policy to attenuate or revoke access — with no shared signing secret. **The transmitter reports
  facts; only local enterprise policy changes enterprise access, and the most restrictive
  authoritative input always wins.**
- **Standards-aligned:** OpenID Shared Signals Framework shapes for transmitter metadata and stream
  lifecycle; the four official CAEP events used only where semantics match exactly; twelve namespaced
  CodeTrials extension events (passport lifecycle, evidence-freshness, objective/authority/agent-card/
  tool/MCP posture, conformance, issuer-key compromise, evidence tampering) that are never presented
  as official OpenID standards; RFC 8417 Security Event Tokens for the signed wire format.
- **Reuses v4.3, never duplicates it:** SETs and receipts are signed through the one v4.3
  signing-provider (Ed25519, no new crypto); `jti` replay dedup reuses the v4.3 replay ledger; permit
  attenuation folds into the v4.3 revocation store; the relying-party policy is extended, not forked;
  the privacy guard is reused.
- **The loop:** deterministic posture-change detection → source-free Agent Assurance Event → RFC 8417
  Security Event Token → push/poll delivery (dry-run by default, SSRF-protected) → independent
  receiver verification (rejecting forged/replayed/stale/reordered/conflicting events) → local policy
  impact → Action Permit revocation without altering the vendor passport → signed Signal Response
  Receipt → tamper-evident signal evidence bundle and Signal Exchange Proof.
- **Enforcement composition:** MCP Enterprise-Managed Authorization stays authoritative and CodeTrials
  assurance is an additional gate; a valid passport can't bypass failed authorization and a valid
  token can't bypass failed assurance; A2A Agent Cards are bound by verified hash, not issued.
- **Surfaces:** a `/api/signals/v1/*` API, Python `SignalClient` and TypeScript `SignalClient` SDKs,
  an upgraded standalone `codetrials-verify` that verifies Security Event Tokens, Signal Response
  Receipts, and Signal Exchange Proofs offline with the public key only, a source-free `/signals`
  product page, a 12-case conformance suite, an 11-case adversarial suite (all fail closed), and
  `codetrials v4.4 readiness`.
- **Honest go-to-market:** a narrow Continuous Agent Assurance Pilot offer/MAP/metrics whose
  commercial evidence starts empty and can never be generated as completed (human legal review
  required); readiness separates technical readiness from human commercial proof, and
  `commercially_proven` is impossible without recorded observed evidence.
- v4.4 is **not** a new identity provider, control tower, SIEM, event bus, generic API gateway,
  certificate authority, public registry, marketplace, billing system, blockchain, or universal
  agent score, and fabricates no customers, revenue, usage, savings, ROI, production, or
  standards-conformance claims.

### External Agent Trust Pilot Runtime (v4.3)

- Turned the technically complete v4.0–v4.2 platform into a real **bilateral** trust workflow where a
  coding-agent vendor and an enterprise operate as **separate trust domains with no shared signing
  secret**. The vendor issues a public-key-signed Assurance Passport; the enterprise imports the
  vendor's *public* key and independently admits/refuses/approves a specific GitHub or MCP action
  with a signed, offline-verifiable Decision Receipt.
- **Public-key signing (the defining change):** a signing-provider interface over HMAC (v4.2 compat),
  Ed25519, and fixtures with an explicit algorithm allowlist that fails closed on `none`/RS256
  substitution; a vendored public-domain RFC 8032 reference Ed25519 (no compiled dependency, honestly
  labelled *not constant-time / development-pilot signing only*); a DSSE-shaped **Envelope v2** whose
  payload type is bound into the signature (type confusion fails); issuer metadata + offline
  public-key discovery; and enterprise **Trust Bundles** with key lifecycle (rotation preserves
  old-key verification, revocation is immediate, offline-first and fail-closed).
- **Assurance Passport v2** binds subject + delegated authority + an evidence manifest (any changed
  evidence invalidates it) to action-specific profiles and objective statuses — never an A-F grade or
  exact safe-agent score. **Delegated authority** rejects confused-deputy/escalation shapes (a child
  only narrows its parent). A deterministic **admission evaluator** takes the most restrictive result
  across issuer/key/algorithm, passport, evidence, authority, profile, and relying-party policy, and
  emits short-lived single-use **Action Permits** and public-key-signed **Decision Receipts** with an
  atomic replay ledger, revocation store, and posture-degradation revocation.
- **Enforcement adapters:** an MCP adapter (source-free authorization-context normalizer that rejects
  raw tokens/tool-args; enterprise authz and assurance must both pass; unknown tools need the
  mutating profile; bypass detection) and a GitHub adapter (reuses the v3.4 webhook verification;
  stronger profiles for workflow/protected-path/merge; unknown authorship escalates to approval;
  dry-run Check Run previews; pre-merge re-evaluation).
- **Bilateral pilot lab** with separate vendor/enterprise fixtures, an end-to-end trusted demo
  (`codetrials exchange bilateral-demo`), a 13-scenario adversarial attack suite that fails closed,
  and observed-vs-target performance/reliability/recovery reports that never fabricate metrics; a
  **pilot appliance** (separate compose bundles, no embedded secrets, onboarding doctor, run-once
  orchestrator, empty metrics, security-review package).
- **Surfaces:** `/api/exchange/v2/*` (v1 preserved), Python + TypeScript v2 SDK clients, an upgraded
  standalone `codetrials-verify <artifact> --public-key <hex>` that verifies Envelope v2 offline with
  the public key only, and a focused `/exchange/pilot` product page.
- **Honest go-to-market:** a narrow External Agent Trust Pilot offer, MAP, and decision gates whose
  commercial criteria start empty and can never be generated as completed (human legal review
  required); a complete source-free v4.3 demo pack; and `codetrials v4.3 scope-check` +
  `codetrials v4.3 readiness` that separate technical readiness from human commercial proof —
  `commercially_proven` is impossible without recorded observed evidence.
- v4.3 is **not** a new scanner/detector, universal agent score, compliance certification, IdP/CA,
  OAuth/OIDC/MCP-auth/Entra/Okta/SPIFFE replacement, public registry, generic gateway, blockchain,
  billing system, hosted SaaS, full A2A runtime, or marketplace, and fabricates no customers, calls,
  pilots, revenue, ROI, savings, testimonials, or production usage.

### Commercial Proof Release

- Added **CodeTrials Commercial Proof** (`codetrials commercial`): it does not expand the product —
  it compresses the technically complete v4.0–v4.2 platform into one focused, sellable offer and
  generates the source-free go-to-market assets needed to run a Commercial Proof Program. The
  objective is commercial validation: secure one agent vendor, one enterprise relying party, and one
  paid bilateral pilot.
- Assets are generated deterministically and honesty-checked: the compressed positioning, the
  three-product ladder (Assessment → Continuous Assurance → Trust Exchange), buyer and agent-vendor
  explainers, three- and ten-minute demo scripts, the paid **External Agent Trust Pilot** scope,
  pricing *hypotheses* with illustrative revenue models, target *profiles* and empty target-list
  templates (never fabricated company names), a metrics scaffold that ships empty, decision gates,
  and a `commercial pack` that bundles a real sample Assurance Passport and signed admission receipt
  from the v4.2 exchange demo.
- Honesty is enforced in code: the guard rejects fabricated customers, logo claims, testimonials,
  production usage, achieved revenue/savings/ROI, and compliance/certification claims, and rejects
  any dollar figure that is not labelled a hypothesis, illustrative, target, or range. Every money
  figure is a planning hypothesis, never a quote or an achieved result.
- The Commercial Proof Release is **not** a claim of traction: `codetrials commercial readiness`
  verifies that the *assets* exist and are honestly framed and source-free, not that any customer has
  paid. Vendor and buyer calls, a design-partner pairing, and a closed paid pilot are human field
  work reported as warnings, never faked.

### Agent Trust Exchange + Relying-Party Enforcement (v4.2)

- Added the **CodeTrials Agent Trust Exchange** (`codetrials exchange`): the zero-trust admission
  layer for AI agents. Before an agent touches GitHub, CI, MCP tools, an internal developer API, or
  another organization, the exchange verifies identity, delegated authority, and current security
  posture, then admits or refuses the *specific action* and returns a signed, independently
  verifiable Decision Receipt. Identity proves who; authority proves what; the **Assurance Passport**
  proves whether the agent is currently trustworthy enough to admit.
- The pipeline runs verify credential → normalize authority → mint Assurance Passport → admit against
  a Relying-Party Policy → issue a Short-Lived Action Permit → enforce it at a gateway (MCP proxy,
  GitHub app, CI admission, sidecar) with bypass detection → federate the decision across
  organizations → feed live posture degradation back into revocation. Every gate fails closed and the
  most restrictive decision wins.
- Credentials are **verified, never issued**: OIDC/JWT, SPIFFE JWT-SVID/X.509-SVID, DID-web,
  capability tokens, MCP auth, OAuth scopes, and CodeTrials identity are accepted as source-free
  presented-credential summaries (never raw tokens); fixture/CodeTrials credentials are HMAC-verified
  while external formats delegate signature verification with honest labels.
- The Agent Trust Exchange is **not** a new identity provider, certificate authority, OAuth
  replacement, generic API gateway, service mesh, secrets manager, blockchain, global public
  registry, payment network, or consumer-agent platform, and it never issues an exact "safe agent"
  score, a security guarantee, or a compliance certification.
- Added Federated Trust Bundles and portable Cross-Organization Assurance Proofs (verifiable offline
  with `codetrials-verify`), the `/api/exchange/v1/*` API, the `codetrials_exchange` (Python) and
  `ExchangeClient` (TypeScript) SDKs, an adversarial attack suite (`codetrials exchange
  attack-suite`) that blocks spoofed identity, over-broad delegation, tampered passports, replay,
  permit reuse, gateway bypass, untrusted issuers, and stale evidence, an `/exchange` product page,
  and `codetrials v4.2 readiness`.

### Continuous AI Agent Assurance Contracts (v4.1)

- Added **CodeTrials Continuous Assurance** (`codetrials contract`): it turns a completed v4.0
  assessment into a continuously evaluated, machine-readable **AI Agent Assurance Contract** with
  signed evidence, remediation commitments, executive reporting, and renewal proof. It composes and
  evaluates the source-free evidence the existing v3.x/v4.0 systems already produce — it introduces
  no new detector.
- The pipeline runs contract → compile → run → results → exceptions/remediation → evidence manifest
  → signed proof → weekly/executive/QBR reports → renewal. Objective statuses are `met`, `at_risk`,
  `breached`, `insufficient_evidence`, `not_applicable`; contract statuses are `healthy`, `at_risk`,
  `breached`, `insufficient_evidence`, `expired`. No fake numeric grades.
- The compiler is deterministic and the run engine is idempotent and hash-chained; the assurance
  proof is independently verifiable offline with `codetrials-verify` and no server, checkout, or
  network.
- CodeTrials Continuous Assurance is **not** a vulnerability scanner, SIEM/SOAR, IAM provider,
  generic fleet manager, legal contract platform, compliance certification product, automated
  remediation service, hosted SaaS, or billing platform, and it never guarantees security or
  fabricates ROI, savings, incident-prevention, customer, revenue, or compliance claims.
- Added a signed, offline-verifiable entitlement (`codetrials entitlement`, packages as categories
  and limits, never per-seat, with a grace period and no destructive lockout), the
  `/api/contracts/v1/*` API, the `codetrials_contracts` (Python) and `ContractClient` (TypeScript)
  SDKs, the Next.js `/contracts` Continuous Assurance surface (12 routes), a deterministic
  16-scenario benchmark, a demo-pack generator, security/privacy hardening, and
  `codetrials v4.1 readiness` with JSON/MD/HTML reports.

### Paid Pilot Appliance + AI Agent Security Assessment Workflow (v4.0)

- Added the **Paid Pilot Appliance** (`codetrials pilot-appliance`) and **AI Coding Agent Security
  Assessment** (`codetrials assessment`): CodeTrials is now a self-hosted, buyer-facing paid pilot a
  real company can install, run, review, and buy. It packages the existing v3.x platform — it is
  not a new detection engine.
- The pilot appliance generates a self-hosted Docker Compose package (no embedded secrets, env
  names only, healthchecks, isolated network, local artifact volume), validates env/secret safety,
  provides a fresh-clone install doctor, and exposes dry-run/confirm-gated lifecycle commands
  (`start`/`stop`/`logs`/`reset`) that never run Docker in tests.
- The assessment workflow runs scope → connect → run → review → remediate → report → proof → renew:
  a guided source-free scope, connection planning, an orchestrated run over the v3.x proof systems,
  finding collection/review (dry-run/confirm-gated, note categories only), a 7/30/60-day remediation
  roadmap, a signed evidence/proof package, buyer-ready report and executive summary, a security
  review package, honest bucketed pilot success metrics, and a continuous-monitoring renewal
  proposal.
- Every public artifact is source-free (categories, buckets, hashes, reason codes, signatures only).
  CodeTrials is not hosted SaaS, billing, multi-tenant cloud, SSO/RBAC, a scanner, or a compliance
  framework pack, and makes no customer, revenue, production, compliance, certification, or ROI
  claims.
- Added the `/api/assessment/v1/*` API, the `codetrials_assessment` (Python) and `AssessmentClient`
  (TypeScript) SDKs, the Next.js `/assessment` workflow (12 routes) with a workflow stepper, a
  deterministic 13-scenario benchmark, a demo-pack generator, security/privacy hardening, and
  `codetrials v4.0 readiness` with JSON/MD/HTML reports.

### Enterprise Evidence Router + Security Workflow Integrations (v3.9)

- Added the **Enterprise Evidence Router** (`codetrials evidence-router`): it routes source-free,
  proof-backed agentic risk findings from Control Tower, Exposure, Identity, MCP Trust, Change,
  Live GitHub/CI, Gateway, ADR, and Trust Center into SIEM, SOAR, ticketing, ChatOps, GitHub, and
  incident-response workflows. The pipeline runs finding → evidence link → routing decision →
  OCSF/ECS normalization → destination previews (Slack, Jira, Linear, GitHub, PagerDuty, Splunk,
  Elastic, Datadog, generic webhook) → privacy validation → signed export proof.
- CodeTrials is the source-free evidence router for AI coding-agent risk; it is **not** a SIEM,
  SOAR, ticketing system, or ChatOps product and does not replace Splunk, Elastic, Datadog, Jira,
  Linear, GitHub, PagerDuty, Slack, or Okta — it complements them.
- Every public artifact is source-free (categories, buckets, hashes, reason codes, signatures only).
  Live exports are **preview-first and dry-run/confirm-gated**, disabled by default, never call an
  external service in tests (mocked transport only), and resolve secrets by env-variable **name**
  only — never storing values or destination identifiers.
- Added the `/api/evidence-router/v1/*` API, the `codetrials_evidence_router` (Python) and
  `EvidenceRouterClient` (TypeScript) SDKs, and the Next.js `/integrations` Integration Center
  (10 routes) with an interactive evidence-routing graph.
- Added a deterministic 17-scenario benchmark suite, a demo-pack generator, security/privacy
  hardening rejecting raw destinations, webhook URLs, tokens, and fake claims, and
  `codetrials v3.9 readiness` with JSON/MD/HTML reports.

### Continuous Agentic Exposure Management — Control Tower (v3.8)

CodeTrials turns the one-time assessment/proof system into a continuous control loop for AI
coding-agent risk. It snapshots agentic exposure posture over time, detects risk drift, validates
controls, tracks policy SLOs, prioritizes remediation, generates weekly/monthly digests, previews
alert/ticket exports, and produces signed continuous evidence. It is not a SIEM/SOAR or ticketing
system and does not replace Splunk, Elastic, Datadog, Jira, Linear, PagerDuty, or Slack — it
complements them. There is no background daemon; alert/ticket exports and remediation are dry-run and
confirm-gated.

- Added source-free posture snapshots composing 13 CodeTrials systems (Exposure, Identity, MCP
  Trust, Change, Live, Gateway, ADR, Trust, Sensor, Red Team, AgentOps, WorkGraph, Skillchain), and
  a risk-drift detector that compares snapshots by hash into drift categories and severity buckets.
- Added continuous control validation (15 controls), a policy SLO engine (10 SLOs, buckets only),
  posture-trend and evidence-freshness tracking, and a triage prioritization engine with bucketed
  priority and confidence.
- Added a dry-run, confirm-gated remediation mobilization planner and source-free alert/ticket
  export previews (9 profiles) that never open a real ticket, send an event, or call an external
  service.
- Added weekly risk digests and monthly control reports, source-free schedule + GitHub Actions
  templates (no daemon) with a run-once orchestrator, a Control Tower evidence bundle, and an
  HMAC-signed continuous-monitoring proof verified generically.
- Added executive report/PR-comment/CI-check artifacts, read-only feeds into Trust, Exposure, ADR,
  Live, and Launch, the `/api/control-tower/v1/*` API, the `codetrials_control_tower` (Python) and
  `ControlTowerClient` (TypeScript) SDKs, and the Next.js `/control-tower` frontend area with an
  interactive risk-drift timeline.
- Added a deterministic Control Tower benchmark suite, demo fixtures and demo pack, source-free
  privacy hardening (`codetrials control-tower privacy-check`) rejecting raw destinations, webhook
  URLs, and SIEM/ticketing identifiers, the v3.8 readiness checklist (`codetrials v3.8 readiness`),
  and architecture, privacy, export-boundary, integration-map, and demo docs.

### Agentic Exposure Management (v3.7)

CodeTrials adds a source-free exposure graph and blast-radius simulator across AI coding agents,
delegated authority, MCP tools, GitHub/CI permissions, changes, Gateway decisions, ADR incidents,
and Trust evidence. It answers what an agent can reach, what damage it could cause, which controls
stop it, what to fix first, and proves the answer. It is not a cloud attack-path management clone or
an IAM/SSO/PAM product and does not replace Wiz, Orca, Prisma Cloud, Okta, Microsoft Entra,
HashiCorp Vault, Delinea, or CyberArk — it complements them. It never scans real clouds, identity
providers, or networks; simulations are safe and non-exploitative; remediation is dry-run and
confirm-gated.

- Added the source-free exposure graph (14 node / 13 edge categories) built from 13 adapters over
  existing Identity/MCP Trust/Change/Live/Gateway/ADR/Trust artifacts, plus bounded-depth exposure
  path enumeration.
- Added the safe, deterministic, non-exploitative blast-radius simulator (ten scenarios), the
  control choke-point finder (ranked by bucketed impact), and the counterfactual policy simulator
  (before/after blast radius, no live policy applied).
- Added the 11-dimension exposure scorecard (buckets, never exact scores), a dry-run, confirm-gated
  remediation planner that never changes real systems, a source-free evidence bundle, and an
  HMAC-signed agentic exposure proof verified generically.
- Added executive report/PR-comment/CI-check artifacts, read-only feeds into Gateway, MCP Trust,
  Identity, Change, Live, Trust, ADR, AgentOps, and WorkGraph, the `/api/exposure/v1/*` API, the
  `codetrials_exposure` (Python) and `ExposureClient` (TypeScript) SDKs, and the Next.js `/exposure`
  frontend area with an interactive Exposure Graph.
- Added a deterministic exposure benchmark suite, demo fixtures and demo pack, source-free privacy
  hardening (`codetrials exposure privacy-check`) rejecting raw labels, cloud/IAM identifiers, and
  fake claims, the v3.7 readiness checklist (`codetrials v3.7 readiness`), and architecture,
  privacy, remediation, integration-map, and demo docs.

### Agent Identity & Authorization Fabric (v3.6)

CodeTrials adds the source-free authorization evidence layer for AI coding agents: it answers whether
an agent was authorized to perform a task with these tools and permissions at this time, and proves
why. It is not an IAM/SSO/PAM provider and does not replace Okta, Microsoft Entra, HashiCorp Vault,
Delinea, CyberArk, or cloud IAM — it complements them. It never grants or auto-revokes real access;
access review and revocation are dry-run and confirm-gated.

- Added the source-free agent identity registry, identity claims, delegation chain (with DOT export),
  and the agent authorization envelope, plus scope-risk and temporal-validity analysis.
- Added the identity policy engine (allow/approve/deny/revoke/insufficient recommendations with
  default/strict/lenient profiles), dry-run access review, and confirm-gated revocation planning that
  never executes a live access change.
- Added the identity evidence bundle and an HMAC-signed authorization proof verified generically, the
  executive report/PR-comment/CI-check artifacts, and read-only feeds into Gateway, MCP Trust,
  Change, Live, Trust, ADR, AgentOps, and WorkGraph.
- Added the `/api/identity/v1/*` API, the `codetrials_identity` Python SDK, and the Next.js
  `/identity` frontend area with an interactive Identity Graph.
- Added a deterministic identity benchmark suite, demo fixtures and demo pack, and source-free
  privacy hardening (`codetrials identity privacy-check`) rejecting raw identity fields, secret-like
  values, and unsupported public claims.
- Added the v3.6 readiness checklist (`codetrials v3.6 readiness`), architecture, privacy-boundary,
  integration-map, and demo docs.

### MCP Trust Fabric + Tool Posture Scanner (v3.5)

CodeTrials is adding a source-free trust and posture layer for MCP servers and agent tools. v3.5
does not rebuild Gateway, Sensor, Context Firewall, Skillchain, ADR, Trust, Change Assurance, Live
GitHub/CI, proof, privacy, or frontend systems; it composes their existing evidence into MCP trust
inventory, posture, policy, MCP-BOM, proof, report, feed, and heatmap surfaces.

- Added the v3.5 integration map documenting reused Gateway/Sensor/Context/Skillchain/ADR/Trust/
  Change/Live/proof/privacy/frontend systems, duplicate-risk areas, the source-free MCP privacy
  model, no-unauthorized-live-scanning boundary, and north-star MCP trust demo path.
- Added the initial `src/codetrials/mcp_trust/` package, managed `.codetrials/mcp-trust/` storage
  layout, `codetrials mcp-trust init/status/doctor/clean`, and strict source-free
  `codetrials mcp-trust config init/validate/show` commands with live discovery and live
  assessments disabled by default.
- Added source-free MCP inventory ingestion/normalization/validation/explanation plus the
  confirm-gated local discovery scaffold through `codetrials mcp-trust inventory ...`, persisting
  only hashes, buckets, counts, and reason codes while rejecting raw server/tool material.
- Added `codetrials mcp-trust auth` and `codetrials mcp-trust oauth` assessment, validation, and
  explanation commands for source-free auth/OAuth posture buckets including missing auth, dynamic
  client registration risk, missing resource indicators, redirect scope risk, and delegated auth risk.
- Added `codetrials mcp-trust descriptors` and `codetrials mcp-trust drift` risk artifacts for
  source-free tool descriptor signals, metadata/capability drift, permission expansion, new/removed
  tools, and rug-pull risk classification.
- Added `codetrials mcp-trust permissions` and `codetrials mcp-trust attest` commands for
  category-only permission/data-flow risk and signed source-free capability attestation fixtures.
- Added `codetrials mcp-trust policy` and `codetrials mcp-trust mcp-bom` commands for
  source-free trust policy decisions and MCP-BOMs spanning inventory, auth, OAuth, descriptor,
  drift, permission, attestation, and policy evidence hashes.
- Added `codetrials mcp-trust evidence` and `codetrials mcp-trust proof` commands for source-free
  evidence bundle hashing, signed MCP Trust proofs, current-artifact verification, and proof-bundle
  zip generation.
- Added source-free MCP Trust HTML/Markdown reports plus `pr-comment latest` and `check latest`
  artifacts for PR-facing summaries, next actions, policy decisions, proof status, and CI-style
  conclusions.
- Added `codetrials mcp-trust feed gateway|change|trust|live|adr` adapters so existing Gateway,
  Change Assurance, Trust Center, Live GitHub/CI, and ADR workflows can consume source-free MCP
  posture buckets, proof status, artifact hashes, and reason codes.
- Added source-free `/mcp-trust` dashboard pages for MCP inventory, auth/OAuth, descriptor/drift/
  permission risk, attestation, policy, MCP-BOM, evidence/proof, reports, and downstream feeds with
  traversal-safe latest-artifact links.
- Added source-free `/api/mcp-trust/v1/*` endpoints plus Python and TypeScript MCP Trust SDK
  clients for health, report, latest-artifact lookup, downstream feed generation, and proof
  verification.
- Added `codetrials mcp-trust benchmark list|run|report` with deterministic source-free scenarios
  for trusted, blocked, approval-required, insufficient-evidence, proof, feed, and report outcomes.
- Added `codetrials mcp-trust demo list|fixture|pack` with deterministic source-free demo fixtures
  and a polished local demo pack containing reports, proofs, feeds, PR/check artifacts, benchmark
  evidence, scripts, architecture notes, and local-demo/privacy limitations.
- Added MCP Trust privacy hardening with `codetrials mcp-trust privacy check`, managed
  `mcp-trust-privacy-check.json`, symlink/path containment checks, structural JSON private-key
  detection, source-free violation categories, and documented MCP Trust privacy boundaries.
- Added MCP Trust documentation polish: README quick path, architecture flow/artifact map,
  source-free demo script, corrected integration-map commands, and links across privacy, dashboard,
  benchmark, demo-pack, API/SDK, report, proof, and feed surfaces.
- Added `codetrials v3.5 readiness` with source-free JSON/Markdown/HTML readiness reports,
  deterministic benchmark/demo/privacy checks, public-artifact guard verification, and v3.5
  release-readiness documentation.

### Live GitHub App + CI Pilot Bridge (v3.4)

CodeTrials is adding a live, pilotable GitHub and CI bridge around the existing **Agentic Change
Assurance** engine. v3.4 does not rebuild v3.3; it adapts GitHub App, GitHub Action, webhook, and
CI events into source-free assurance artifacts and prepares dry-run PR check/comment previews.

- Added the v3.4 integration map documenting reused v3.3 change assurance, Sensor GitHub, Pilot
  GitHub App/webhook, proof/privacy, and frontend source-free systems.
- Documented the dry-run-by-default and `--confirm`-required boundary for any future live GitHub
  check/comment publishing.
- Added the initial `src/codetrials/live/` package, managed `.codetrials/live/` storage layout,
  `codetrials live init/status/doctor/clean`, and strict source-free `codetrials live config`
  init/validate/show commands with live publishing disabled by default.
- Added least-privilege `codetrials live github app` manifest profiles, permission explanations,
  and local GitHub config init/validate/doctor commands that store environment variable names only
  and never private key material, webhook secret values, source, diffs, prompts, or logs.
- Added source-free `codetrials live webhook` fixture/request verification, local-only receiver
  scaffold status/stop commands, delivery deduplication, and fixture replay into early normalized
  live events without persisting raw bodies, secrets, repo names, URLs, identities, or diffs.
- Added live GitHub event normalization for pull request, review, check, workflow, push, and comment
  events plus `codetrials live change-record from-event`, adapting normalized source-free live
  events into validated v3.3 Agentic Change Assurance records.
- Added source-free live scanner status ingestion and `codetrials live assurance run|explain`,
  reusing v3.3 change policy, evidence bundle, and proof modules to produce approve/review/block/
  insufficient live assurance runs from normalized GitHub events.
- Added source-free GitHub check and PR comment previews plus dry-run/confirm-gated publish
  scaffolds that map live assurance recommendations to GitHub conclusions without making live
  network calls in tests.
- Added `codetrials live ci github-actions generate|validate|explain` for observe-only,
  comment-only, check-required, and strict-gate pilot workflows with dry-run publishing, artifact
  upload, safe permissions, and no embedded tokens.
- Added live pilot health/doctor reporting plus source-free `codetrials live pilot package|report`
  handoff artifacts for GitHub App setup, CI workflow review, assurance previews, proof samples, and
  troubleshooting.
- Added source-free `/live` frontend pages for GitHub App setup, webhook normalization, CI bridge,
  live runs, readiness, preview cards, run graph, and pilot next-action rail.
- Added source-free local `/api/live/v1/*` endpoints plus Python and TypeScript Live SDK clients
  for webhook normalization, assurance runs, check/comment previews, health/readiness, and CI
  workflow generation without making live GitHub calls in tests.
- Added the deterministic `codetrials live-benchmark` suite with 14 source-free scenarios covering
  live approvals, review/block decisions, webhook rejection, preview privacy, and CI template
  validation plus JSON/HTML benchmark outputs.
- Hardened live public artifact handling with recursive raw-payload rejection, forbidden substring
  and fake-claim checks, secret environment value rejection, confirm-gate/default dry-run coverage,
  and managed output path containment helpers.
- Added v3.4 Live GitHub + CI Pilot Bridge architecture, GitHub App flow, CI bridge, privacy,
  permission, demo-script, and readiness documentation.
- Added `codetrials v3.4 readiness`, producing source-free JSON, Markdown, and HTML readiness
  reports for live modules, CLI/API/SDK/frontend/docs coverage, deterministic benchmarks, privacy
  checks, release checks, and optional local command gates.

### Agentic Change Assurance + Evidence Graph (v3.3)

CodeTrials adds **Agentic Change Assurance + Evidence Graph**, a source-free assurance layer for
AI-agent-authored changes. It complements Snyk, SonarQube, Semgrep, GitHub Code Scanning, CodeQL,
Dependabot, and code review by ingesting scanner status as evidence rather than replacing scanners
or storing source material.

- Added the `src/codetrials/change/` backend package for source-free change records, external
  scanner evidence, agentic context linking, co-active change risk, policy decisions, evidence
  bundles, local-demo provenance, signed change assurance proofs, GitHub PR/check artifacts,
  reports, deterministic fixtures, benchmark/demo-pack generation, API routes, SDK surfaces, and
  aggregate-only Trust/Intelligence/Console feeds.
- Added `codetrials change ...` commands for local workspace initialization, status/doctor/clean,
  record/scanner/context/conflict/policy/evidence/provenance/proof/report/GitHub artifact flows,
  demo fixtures, demo packs, and `codetrials change feed trust|intelligence|console --out ...`.
- Added frontend `/change`, `/change/evidence`, `/change/policy`, `/change/scanners`,
  `/change/conflicts`, `/change/proof`, and `/change/demo` pages plus reusable Evidence Graph,
  proof, source-free banner, limitations, artifact hash, and demo timeline components that preserve
  the v3.2 source-free UI and `local_demo`/sample labeling.
- Added architecture, scanner bridge, policy, privacy-boundary, proof-model, demo-script, and
  readiness documentation that clearly positions CodeTrials as complement-not-replace assurance,
  including Agentic Change Assurance aliases for the original Change Control docs.
- Added `codetrials v3.3 readiness`, producing source-free JSON, Markdown, and HTML readiness
  reports under `.codetrials/readiness/` and checking v3.3 backend, CLI, API/SDK, frontend, docs,
  feeds, tests, release-check coverage, and optional local command reminders.
- All v3.3 artifacts remain source-free: no source code, raw diffs, prompts, completions, logs,
  terminal output, repo names, URLs, secrets, contact identifiers, customer data, or fake customer/
  revenue/production/compliance claims.

### Product Experience + Threat Demo Lab (v3.2)

CodeTrials adds a premium, source-free **product frontend** — a separate Next.js app under
`frontend/` that makes the existing backend understandable, impressive, and demoable. The
Python/FastAPI backend is unchanged and remains the source of truth; the frontend consumes existing
APIs and bundled source-free demo artifacts only.

- New Next.js App Router app (TypeScript + Tailwind + shadcn-style ui + Motion + React Flow +
  Playwright) with 13 routes: `/` landing, `/demo` (+ `risky-agent-session`, `mcp-tool-risk`),
  `/console` (+ `setup`, `sessions`, `incidents`, `trust`, `evidence`), `/reports`, `/proof`,
  `/docs/start-here`.
- Signature visual: the CodeTrials Evidence Graph (Agent → Tool → Permission → Decision → Incident →
  Trust Gap → Proof) rendered in React Flow with click-to-inspect; an 8-step interactive threat
  timeline; a polished console (left nav, source-free status bar, recommended-action rail); a sample
  reports gallery; and a proof viewer with a live tamper demo.
- Dark graphite design system, source-free UI guard (`lib/privacy.ts`) and fake-claim guard, seven
  `docs/design/*` docs, and CLAUDE.md frontend rules. Vitest component/privacy tests + Playwright
  route/privacy/screenshot QA at desktop/laptop/tablet/mobile breakpoints.
- New `codetrials v3.2 readiness` command verifies the frontend app, routes, components, design
  docs, and guards. Local-first, source-free; no source code, prompts, logs, diffs, repo names,
  URLs, secrets, or fake customer/revenue/production/compliance claims.

### Public Launch Surface (v3.1)

CodeTrials is adding a public launch and founder-led-sales layer for the AI Coding Agent Security
Assessment wedge. It will package the existing Launch Kit, Console, Sensor, Gateway, ADR, Trust,
Pilot Runtime, Red Team, proof, dashboard, API, SDK, and report surfaces into source-free public
positioning, demo-request, sample-report, pipeline, sales-call, pilot-conversion, validation, and
readiness assets without rebuilding the underlying security systems.

- Added the v3.1 integration map documenting existing modules to reuse, modules to extend,
  duplicate-risk areas, public site architecture, demo microsite architecture, sample report gallery
  architecture, founder-led pipeline architecture, sales-call workflow, pilot-conversion workflow,
  privacy/honesty validation boundaries, test strategy, and the minimum public launch path.
- Added the initial `codetrials market` command group with managed `.codetrials/market/latest`
  storage plus `init`, `status`, `doctor`, and confirm-gated `clean` commands for source-free
  positioning, demo-request, report-gallery, pipeline, sales-call, and launch-readiness artifacts.
- Added strict Public Launch Surface configuration through `codetrials market config
init|validate|show`, including source-free defaults for the assessment offer, demo CTA, buyer
  persona buckets, site-generation switches, and founder-led pipeline stages.
- Added the Public Launch Surface positioning engine with `codetrials market positioning
generate|explain|export`, producing narrow source-free assessment positioning while rejecting
  broad platform messaging and fake public claims.
- Added `codetrials market landing-page generate|validate` for Markdown and standalone HTML public
  landing-page copy with required privacy-model, sample-output, buyer-fit, pilot-offer, FAQ, and CTA
  sections plus fake-claim validation.
- Added `codetrials market demo-request schema|sample|validate` for source-free, bucketed demo
  request intake artifacts that require no names, emails, companies, URLs, repositories, prompts,
  raw logs, diffs, source code, or secrets.
- Added `codetrials market demo-site generate|validate` for a self-contained source-free public
  product demo microsite covering setup, telemetry, agent sessions, ADR, Trust Center, evidence,
  proof, and assessment deliverables with local-demo/sample labels and sample-report links.
- Added `codetrials market report-gallery generate|validate` for public-safe sample report
  galleries that index console, sensor, ADR, trust, security-review, proof, and assessment-summary
  artifacts with local-demo/sample labels, hashes, missing-report warnings, and privacy validation.
- Added `codetrials market docs-entry generate|validate` for a source-free `docs/start-here.md`
  flow linking technical evaluators to core architecture, privacy, demo, sample-report, pilot, and
  setup docs while checking required sections, links, and public-safe privacy boundaries.
- Added `codetrials market pipeline init|validate|add-lead|move-lead|summary` for a lightweight
  local founder-led pipeline with category-only lead fields, generated lead IDs, stage movement,
  source-free summaries, and privacy validation that avoids names, emails, companies, and URLs.
- Added `codetrials market sales-call plan|notes-template|score-notes` for persona-specific
  source-free discovery/demo call plans, structured editable notes, qualification scoring, red-flag
  handling, and privacy validation for sales-call artifacts.
- Added `codetrials market pilot-conversion plan|checklist|package` to turn qualified demo leads
  into source-free pilot packages composed from v3.0 Launch Kit scope, MAP, success criteria,
  security-review, proposal, follow-up, and decision-checklist artifacts.
- Added `codetrials market outreach-sequence generate|validate` for persona-specific founder-led
  outreach sequences covering initial, follow-up, post-demo, pilot-proposal, and closed-lost
  learning messages with source-free, no-automation, no-fake-traction, and privacy validation.
- Added `codetrials market analytics schema|sample|validate` for privacy-preserving launch
  analytics events across landing-page, demo-request, report-gallery, docs, manual outreach,
  discovery, pilot-scope, proposal, and pilot-start milestones without names, emails, companies,
  URLs, IPs, repositories, or secrets.
- Added `codetrials market validate-public-assets` plus `explain` to hard-fail public launch
  assets containing forbidden private data, secrets, unlabeled demo content, fake customer/revenue,
  fake production, fake compliance, testimonial, or unverified proof claims.
- Added `codetrials market launch-checklist` plus `validate` for a source-free public launch
  checklist covering landing page, demo site, sample reports, docs, demo request, pipeline,
  sales-call, pilot-conversion, public-asset-validation, and clearly manual demo-video/outreach-list
  gates.
- Added `codetrials market report --format html|markdown` for founder/operator-readable market
  readiness reports across positioning, landing page, demo site, report gallery, pipeline,
  sales-call, pilot-conversion, analytics, public-asset validation, launch checklist, next steps,
  and limitations with source-free privacy validation.
- Added Public Launch Surface dashboard routes under `/app/market`, covering positioning, site,
  demo, reports, pipeline, sales calls, launch checklist, and readiness with source-free status
  cards, category-only pipeline summaries, checklist visibility, and no artifact-body rendering.
- Added Public Launch Surface API routes under `/api/market/v1/*` for positioning, landing page,
  demo site, report gallery, demo-request schema, pipeline, sales-call planning, pilot-conversion
  planning, public-asset validation, and readiness, including OpenAPI generation, token auth, path
  containment, and private-input rejection.
- Added Python and TypeScript Public Launch Surface SDKs with `MarketClient` helpers for
  positioning, landing page, demo site, report gallery, demo-request schema, pipeline init/add/move,
  sales-call planning, pilot-conversion planning, public-asset validation, and readiness plus
  runnable SDK examples.
- Added the deterministic `codetrials market-benchmark` suite with `list`, `run`, and `report`
  commands covering positioning, landing page, demo-site, report-gallery, pipeline, sales-call,
  pilot-conversion, fake-claim rejection, forbidden-data rejection, and public-asset validation
  scenarios with local-only source-free scoring.
- Added `codetrials market demo-pack` to generate a polished source-free public launch demo pack
  with positioning, landing page, demo microsite, report gallery, docs entrypoint, demo-request
  schema, pipeline sample, sales/pilot assets, validation, market report, and screenshot checklist.
- Added Public Launch Surface market, sales, validation, privacy-boundary, and v3.1 readiness
  documentation covering the local buyer path from landing page to discovery and pilot workflow.
- Added `codetrials v3.1 readiness`, producing source-free JSON, Markdown, and HTML readiness
  reports across market commands, config, positioning, landing page, demo request, demo site, report
  gallery, docs entry, pipeline, sales-call, pilot-conversion, outreach, analytics, public-asset
  validation, benchmark, demo-pack, release-check, README, and CHANGELOG coverage.

### Design Partner Launch Kit (v3.0)

CodeTrials is adding a source-free **Launch Kit** for repeatable AI Coding Agent Security Assessment
sales discovery, design-partner pilots, and paid-assessment handoffs. It packages existing Console,
Pilot Runtime, Sensor, Gateway, ADR, Red Team, Trust Center, proof, report, dashboard, API, SDK, and
demo surfaces instead of rebuilding another security engine.

- Added the v3.0 integration map documenting modules to reuse/extend, duplicate-risk areas, buyer
  workflow architecture, assessment/proposal/outreach/pilot-summary architecture, privacy
  boundaries, test strategy, and the minimum demo-call-to-pilot-proposal path.
- New `codetrials launch` command group with source-free `.codetrials/launch/latest` storage plus
  `init`, `status`, `doctor`, and confirm-gated `clean` commands for the Launch Kit workflow.
- Added strict Launch Kit config generation and validation through `codetrials launch config
init|validate|show`, including source-free defaults, pricing bands, and buyer personas.
- Added the Launch Kit buyer persona library with `codetrials launch personas list|show|export`,
  covering AppSec, platform, developer productivity, AI governance, security management, startup
  CTO, VP Engineering, and CISO discovery angles.
- Added the source-free Launch Kit intake model with `codetrials launch intake create|validate|explain`
  for bucketed buyer discovery without requiring names, emails, company names, URLs, source, prompts,
  logs, or secrets.
- Added bucketed Launch Kit qualification scoring with `codetrials launch intake score`, score
  explanations, and source-free intake HTML reports for qualified/maybe/unqualified/discovery states.
- Added neutral Launch Kit discovery-question generation with `codetrials launch discovery
questions|guide`, covering persona-specific prompts and core AI-agent adoption/security categories.
- Added source-free pilot scope generation with `codetrials launch scope generate|validate|report`,
  covering GitHub, MCP, CI, ADR, Trust Center, regulated-fintech, startup, and assessment-lite
  profiles with explicit privacy boundaries and local HTML validation reports.
- Added source-free mutual action plan generation with `codetrials launch map generate|report`,
  supporting scope-backed and 7-day, 14-day, and 30-day timelines with separated buyer and
  CodeTrials responsibilities from kickoff through paid pilot or assessment decisions.
- Added measurable pilot success criteria with `codetrials launch success-criteria generate|report`,
  producing source-free JSON plus HTML summaries for pending, successful, partial, and failed pilot
  criteria without inventing buyer outcomes.
- Added an honest objection-handling library with `codetrials launch objections list|show|generate`,
  covering privacy, source/prompt storage, install friction, GitHub/MCP/CI access, legal review,
  budget, build-vs-buy, readiness, and existing-tool objections with evidence and limitations.
- Added source-free assessment package building with `codetrials launch assessment build|validate|
summary`, indexing existing artifacts by category, warning on missing optional evidence, producing
  executive summaries, and excluding private artifact contents from buyer-facing packages.
- Added source-free remediation summaries with `codetrials launch remediation summarize|report`,
  mapping ADR, Trust, Gateway, Red Team, Sensor, proof, privacy, credential, and GitHub evidence to
  buyer-safe recommendations with artifact hashes and private-data warnings.
- Added `codetrials launch security-review-package`, generating a design-partner-ready source-free
  review folder with architecture, privacy, data handling, GitHub/MCP/CI permission notes, proof
  model, threat model, sample reports, sample proof verification, and security FAQ.
- Added suggested early-stage pricing/package definitions with `codetrials launch pricing
explain|export`, covering feedback calls, design partners, paid assessments, serious pilots,
  mid-market assessments, and future monitoring without revenue promises.
- Added source-free proposal generation with `codetrials launch proposal generate --tier ...`,
  producing design-partner, paid-assessment, and serious-paid-pilot proposals with scope,
  deliverables, privacy boundaries, timeline, success criteria, pricing tier, limitations, and
  next steps.
- Added honest persona-targeted outreach emails with `codetrials launch outreach email`, including
  short 20-minute feedback-call asks for AppSec, platform, startup CTO, and the rest of the Launch
  persona library without fake traction or spammy claims.
- Added concise LinkedIn and follow-up outreach with `codetrials launch outreach linkedin|followup`,
  covering every Launch persona and post-demo, no-response, and pilot-proposal stages with honest
  20-minute feedback-call asks.
- Added source-free demo script generation with `codetrials launch demo-script generate`, producing
  3-minute, 10-minute, and 30-minute buyer-demo scripts that follow the exact problem-to-next-steps
  flow without module overload, private data, fake customer claims, or compliance overclaims.
- Added buyer one-pager generation with `codetrials launch one-pager generate`, producing Markdown
  and standalone HTML summaries of the assessment offer, buyer fit, workflow, deliverables, privacy
  model, sample outputs, pilot offer, and feedback-call CTA without fake traction or overclaims.
- Added source-free pilot summary generation with `codetrials launch pilot-summary generate|report`,
  summarizing connected evidence categories, observed signals, detected warnings, validation status,
  generated evidence, remaining gaps, next steps, paid-pilot recommendation, and limitations without
  inventing outcomes or exposing private assessment contents.
- Added honest case-study draft generation with `codetrials launch case-study draft|validate`,
  enforcing allowed labels, source-free candidate language, and fake-claim rejection for customer
  names, emails, URLs, ROI, revenue, production-success, compliance, audit, and raw-data claims.
- Added aggregate Launch report generation with `codetrials launch report`, producing source-free
  HTML or Markdown readiness reports across qualification, scope, MAP, success criteria,
  assessment, security review, proposal, outreach, pilot summary, case-study status, readiness,
  next steps, and limitations.
- Added source-free Launch Kit dashboard routes at `/app/launch` plus intake, scope, assessment,
  proposal, outreach, pilot-summary, and readiness detail pages, showing artifact readiness without
  rendering private artifact contents.
- Added local Launch Kit API endpoints under `/api/launch/v1/*` for intake, scoring, scope, MAP,
  success criteria, assessment, proposal, outreach, pilot summary, case-study draft, and readiness
  with source-free JSON summaries and private-input rejection.
- Added Python and TypeScript Launch Kit SDK clients plus examples for driving the end-to-end
  launch workflow locally or through the `/api/launch/v1/*` API.
- Added the deterministic `codetrials launch-benchmark` suite with intake, proposal, assessment,
  outreach, and case-study scenarios plus JSON and HTML local-demo reports.
- Added `codetrials launch demo-pack`, generating a complete source-free local-demo Launch Kit
  package with intake, qualification, scope, MAP, success criteria, assessment, security review,
  proposal, outreach, pilot summary, case-study draft, launch report, scripts, and screenshot
  checklist artifacts.
- Added the v3.0 Launch Kit documentation set across architecture, buyer personas, discovery,
  pilot scope, mutual action plans, pricing, outreach, demo guidance, privacy boundaries, and
  readiness expectations.
- Added `codetrials v3.0 readiness`, producing source-free JSON, Markdown, and HTML readiness
  reports for the Design Partner Launch Kit and checking Launch modules, docs, tests, demo pack,
  benchmark, redaction, fake-claim rejection, README, and changelog coverage.

### Unified Console (v2.9)

CodeTrials adds a thin, local-first **Unified Console** that summarizes setup, source-free agent
sessions, ADR incidents, Trust Center posture, evidence, proofs, reports, and recommended next
actions from existing `.codetrials/<area>/latest` artifacts — without exposing source code, prompts,
diffs, logs, repo names, or secrets. It reuses and summarizes; it does not rebuild any subsystem.

- New `codetrials console` command group: `init/status/doctor/clean/reasons`, `config init|validate|
show`, `schema export|validate`, `build-state`/`validate-state`/`state explain`, `proofs
verify-linked|explain`, `health`, `report`, `demo-state`/`demo-state list`, and `export-demo`.
- One `console-state.json` powers five areas (Setup, Sessions, Incidents, Trust, Evidence) built from
  whatever artifacts exist; missing optional systems become warnings. Sessions sort by risk;
  incidents surface critical-first; recommended actions are prioritized most-severe-first.
- Linked proofs are verified **generically** across Sensor/Pilot/ADR/Trust/Gateway/Red Team (each
  proof signs its dict-minus-signature identically), so any tampered proof invalidates itself.
- 10 `/app/console/*` dashboard routes, `/api/console/v1/*` API, Python + TypeScript `ConsoleClient`
  SDKs, `console-benchmark` (10 scenarios), a 12-file demo export, and `codetrials v2.9 readiness`.
  Source-free, observe-only, local-first; no new backend, hosted SaaS, billing, RBAC, or SSO.

### Agent Telemetry Sensor Runtime (v2.8)

CodeTrials adds a source-free **Agent Telemetry Sensor Runtime** for AI coding agents: capture,
normalize, export, replay, and prove privacy-preserving telemetry without storing source code,
prompts, diffs, logs, or secrets.

- New `codetrials sensor` command group: `init/status/doctor/clean`, canonical telemetry
  `schema export|validate|explain|migrate|compatibility`, `privacy policy init|validate` +
  `privacy check` (source-free/strict/internal-demo profiles).
- Source ingestion: `sensor github ingest-fixture|verify-signature` (HMAC-SHA256 + delivery dedup),
  `sensor mcp ingest-fixture|auth-check|privacy-check`, `sensor ci ingest-fixture`, and
  `sensor run` (fixture/dry-run/local-confirmed local agent wrapper, observe-first).
- `sensor normalize` projects GitHub/MCP/CI/local-agent/Gateway/ADR/Trust events onto the canonical
  schema with deterministic trace/session hashes and privacy-rejects forbidden originals.
- `sensor store` (hash-chained, tamper-evident, summarize/compact), `sensor export`
  (otlp-json/jsonl/splunk-hec/elastic/sigma/markdown), `sensor replay` (deterministic, read-only),
  and `sensor feed gateway|adr|trust|redteam`.
- `sensor proof latest|verify|explain|bundle` (HMAC signature over 15 artifacts), `sensor report`,
  `sensor metrics`, `sensor load-fixture`/`load-test`/`reliability check`, GitHub artifacts
  (`pr-comment`/`issue-comment`/`check`), `sensor schedule`, and aggregate-only
  `sensor intelligence` contribution.
- `/app/sensor/*` dashboard routes, `/api/sensor/v1/*` API, Python + TypeScript `SensorClient` SDKs,
  `sensor-benchmark` (17 scenarios), `sensor demo-pack`/`pilot-package`, and `codetrials v2.8
readiness`. Local-first, source-free, observe-first; no hosted SaaS in v2.8.

### Production Pilot Runtime (v2.7)

CodeTrials is adding a source-free Production Pilot Runtime for live-shaped design-partner pilots.
Current work includes the integration map, managed `.codetrials/pilot/latest` storage, safe init /
status / doctor / clean commands, and now a strict pilot configuration schema plus hardened
Docker Compose and Helm deployment bundles with validation and secret/privacy checks.

- New `codetrials pilot config init|validate|show` commands generate and validate an editable
  observe-only config (`version: "1.0"`, `privacy_profile: source-free`) with explicit integration
  and downstream toggles.
- New `codetrials pilot deploy bundle|validate|security-check` commands generate local
  Docker Compose and Helm pilot bundles, verify required files, and fail bundles with secret-like
  values or unsafe privacy defaults.
- `codetrials pilot doctor` now supports `--format json --out ...` plus
  `codetrials pilot doctor explain ...`, with preflight checks for config/privacy artifacts,
  GitHub App/webhook/MCP/CI readiness, writable storage, proof/redaction utilities, and downstream
  ADR/Trust availability.
- New `codetrials pilot github-app manifest|validate|permissions explain` commands generate
  least-privilege, source-free GitHub App manifests for `observe-only`, `pr-protection`,
  `adr-monitoring`, and `trust-evidence` profiles without generating or storing private keys.
- New `codetrials pilot webhook start|status|stop|verify-signature` commands provide a local
  fixture-mode webhook receiver state file, confirm-gated stop behavior, and signed-fixture
  verification without external calls or persisted secrets.
- New `codetrials pilot github ingest-webhook-fixture|normalize|report` commands ingest supported
  GitHub webhook fixtures into source-free telemetry, flag agent-like activity, and render a local
  HTML summary without raw PR/issue/comment text, paths, names, or emails.
- New `codetrials pilot mcp sensor-config` generator/validator/explainer emits observe-by-default
  MCP sensor configs, supports explicit proxy/disabled/fixture modes, and forbids raw tool
  inputs/outputs and secrets.
- New `codetrials pilot mcp ingest-fixture|normalize|privacy-check` commands ingest MCP tool-call
  fixtures into source-free telemetry, normalize tool/permission buckets, and reject raw
  inputs/outputs or secret-like content before persistence.
- New `codetrials pilot ci github-actions connect-fixture|normalize|report` commands ingest
  GitHub Actions CI fixture telemetry, represent failed and suspicious test-suppression signals, and
  render source-free public reports without raw logs, paths, names, or workflow YAML.
- New `codetrials pilot agents ingest-fixture|normalize|report` commands ingest agent session
  fixture telemetry, bucket known/unknown agent categories, and produce source-free reports without
  raw prompts, completions, file paths, or terminal output.
- New `codetrials pilot telemetry schema export|validate|explain` commands publish and verify the
  versioned source-free telemetry contract for GitHub, MCP, CI, agent, Gateway, ADR, Trust, privacy,
  and unknown event categories.
- New `codetrials pilot privacy policy init|validate` and `codetrials pilot privacy check` commands
  generate source-free/strict/internal-demo privacy policies and reject raw prompts, completions,
  diffs, code, terminal output, secrets, paths, names, emails, URLs, repo names, and customer data
  before downstream use.
- New `codetrials pilot telemetry normalize|validate|explain` commands merge GitHub, MCP, CI, and
  agent connector outputs into one source-free downstream telemetry model with conservative unknown
  event handling, hashes, buckets, labels, decisions, risk, and validation.
- New `codetrials pilot events store|verify|summarize` commands persist normalized pilot telemetry
  as privacy-preserving JSONL with hash-chain tamper detection and bucket-only summaries.
- New `codetrials pilot refresh plan|once|explain` commands create source-free downstream refresh
  plans, feed pilot telemetry projections into ADR, index pilot artifacts in Trust evidence, and
  warn instead of failing when optional downstream systems are unavailable.
- New `codetrials pilot feed gateway` and `codetrials pilot feed gateway explain` commands map
  normalized pilot MCP/tool telemetry into Gateway-compatible call categories, preserving
  permission/credential buckets, data labels, decisions, and privacy guarantees.
- New `codetrials pilot feed adr` and `codetrials adr ingest pilot` commands transform normalized
  pilot telemetry into ADR-compatible projections and sessions for clean, suspicious, and critical
  pilot activity without storing raw prompts, logs, diffs, paths, or source.
- New `codetrials pilot feed trust` command writes source-free pilot telemetry evidence and builds
  a Trust Center feed where pilot proof, report, and telemetry artifacts are indexed with freshness.
- New `codetrials pilot health` and `codetrials pilot readiness-summary` commands summarize pilot
  readiness, export JSON health, and separate blocking setup issues from advisory telemetry/feed
  gaps for design-partner go/no-go checks.
- New `codetrials pilot onboard`, `codetrials pilot onboard checklist`, and
  `codetrials pilot onboard status` commands generate profile-specific onboarding plans, render the
  full pilot checklist, and show progress across install, deployment, privacy, GitHub, webhooks,
  MCP, CI, telemetry, ADR, Trust, reporting, and security-review package readiness.
- New `codetrials pilot security-review-package` command writes a source-free design-partner
  review bundle with architecture, deployment, privacy/data-handling, permissions, threat model,
  sample report/proof, FAQ, runbook, GitHub App manifest, telemetry schema, and privacy policy
  artifacts without unsupported compliance/customer/security claims.
- `codetrials pilot report --out ...` now generates the Production Pilot Runtime buyer report when
  no legacy pilot ID is supplied, with HTML/Markdown output covering deployment, integrations,
  privacy, telemetry, Gateway/ADR/Trust feeds, risk findings, next steps, limitations, and proof
  verification while preserving `codetrials pilot report <pilot-id>` for legacy pilot workspaces.
- New `codetrials pilot proof latest|verify|explain|bundle` commands hash the required pilot
  runtime artifacts, verify tampering/missing evidence, render human-readable proof explanations,
  and package the proof plus hashed artifacts without storing forbidden raw/private fields.
- New `codetrials pilot pr-comment latest`, `codetrials pilot issue-comment latest`, and
  `codetrials pilot check latest` commands generate GitHub-native, source-free pilot status
  artifacts with explicit pass/warn/fail states derived from health and proof verification.
- New `codetrials pilot schedule create|validate|github-actions-template` commands generate
  source-free hourly/daily/weekly pilot schedule configs and GitHub Actions templates while making
  clear that CodeTrials starts no background scheduler.
- New `codetrials pilot metrics` and `codetrials pilot metrics report` commands summarize
  source-free local pilot operational counters for integrations, telemetry, privacy rejections,
  refreshes, feeds, reports, security packages, and proofs without production/customer/revenue
  claims.
- The local dashboard now exposes `/app/pilot` plus config, deploy, GitHub, webhooks, MCP, CI,
  agents, telemetry, privacy, events, refresh, health, reports, proofs, metrics, and readiness
  pages using escaped source-free summaries.
- New local `/api/pilot/v1/*` endpoints initialize pilot storage, report status/doctor/health,
  accept source-free GitHub/MCP/CI/agent event batches, normalize telemetry, run privacy checks,
  refresh downstream feeds, verify proofs, and expose metrics with forbidden-field rejection.
- Added Production Pilot Runtime Python/TypeScript SDK clients plus examples for pilot init, status,
  deploy/GitHub manifest generation, source-free event ingestion, telemetry normalization, privacy
  checks, refresh, health, proof lookup/verification, and metrics.
- Runtime initialization now writes the same normalized config used by validation, keeping pilot
  storage, deployment, and docs aligned around source-free defaults.

### Agent Trust Center (v2.6)

CodeTrials adds the Agent Trust Center — AI-governance evidence automation. It indexes the evidence
existing layers already produce (Gateway, Enterprise Gateway, Red Team, ADR, Skillchain, WorkGraph,
AgentOps, audit logs, and signed proofs), verifying every area's proof generically; measures
evidence freshness; builds a category-level governance inventory; evaluates a library of AI-agent
governance controls; maps controls to AI-governance frameworks (ISO 42001, NIST AI RMF, EU AI Act
readiness, SOC 2-style AI-agent controls, OWASP LLM/agentic risks, CSA MAESTRO, internal policy,
customer/vendor/privacy reviews) as **readiness signals, not certifications**; scores trust posture
in buckets; finds governance gaps and builds a remediation roadmap; generates evidence-backed
security-questionnaire answers; produces a redacted customer-facing Trust Center, an audit package,
an OSCAL-style export, and a signed, independently verifiable trust proof; and renders a buyer-ready
governance report.

- New `codetrials trust` command group: `init`/`status`/`doctor`/`clean`, `evidence`
  (`index`/`verify-index`/`freshness`), `inventory`, `controls`, `frameworks` (`map`), `score`,
  `gaps`, `roadmap`, `questionnaire` (`generate`/`answer`), `center`, `diff`, `exceptions`,
  `export` (`oscal`/`control-results`), `proof` (`latest`/`verify`), `audit-package`, `report`,
  `pr-comment`/`issue-comment`/`check`, `schedule`, `metrics`, `policy-template`, `demo-fixture`,
  `demo-pack`, `pilot-package`; plus `codetrials trust-benchmark` and `codetrials v2.6 readiness`.
- New `src/codetrials/trust/` package, `/app/trust/*` dashboard, `/api/trust/v1/*` API, and
  Python/TypeScript SDK clients (`TrustClient`).
- Reuses (never rebuilds) proof signing/verification, redaction, evidence, and the existing control
  engines. Evidence-backed, local-first, privacy-preserving, and honest about limitations: **no
  legal advice; no ISO/SOC 2/EU AI Act/auditor claims; no fabricated customers, revenue, usage,
  compliance status, or certifications; no fake audit evidence.** Every public artifact carries only
  categories, buckets, hashes, reason codes, and signatures.

### Agent Detection & Response (v2.5)

CodeTrials adds Agent Detection & Response (ADR), the detection-and-response layer for AI coding
agents. ADR ingests telemetry from the Gateway, Enterprise Gateway, Red Team, AgentOps, Skillchain,
WorkGraph, GitHub, MCP, CI, and secrets layers, normalizes agent sessions, detects risky behavior
with an explicit signal-based detection registry, correlates detections into incidents, scores risk
in buckets, builds investigation timelines, recommends confirm-gated responses that route to the
existing Gateway/Skillchain/WorkGraph/Release actuators, and produces signed incident evidence and
SOC/SIEM-ready alerts (generic-json, Splunk-HEC, Elastic, Sigma, markdown).

- New `codetrials adr` command group: `init`/`status`/`doctor`/`clean`, `ingest`, `sessions`,
  `detections`/`detections pack`, `detect`, `baseline`, `correlate`, `incidents`, `score`,
  `investigate`, `response-plan`, `respond`, `export`, `incident-feedback`, `evidence`, `proof`,
  `report`, `pr-comment`/`issue-comment`/`check`, `schedule`, `metrics`, `demo-fixture`,
  `demo-pack`, `pilot-package`; plus `codetrials adr-benchmark` and `codetrials v2.5 readiness`.
- New `src/codetrials/adr/` package, `/app/adr/*` dashboard, `/api/adr/v1/*` API, and
  Python/TypeScript SDK clients (`AdrClient`).
- Reuses (never rebuilds) proof signing, redaction, evidence, and the existing control engines.
  Local-first, fixture-first, deterministic, non-destructive, confirm-gated for mutation, and
  privacy-preserving: every public artifact carries only categories, buckets, decisions, reason
  codes, hashes, and signatures.

### Continuous Agent Red Team + Security Validation (v2.4)

CodeTrials adds a continuous, safe, fixture-based red team that attack-tests AI coding-agent controls
— MCP tools, skills, WorkGraphs, GitHub workflows, CI, and gateway policies — and proves which
realistic attacks are blocked, warned, gated, or bypassed. It **validates existing controls** rather
than rebuilding them: each scenario invokes a real control (gateway policy/data-flow, Skillchain
scanner/signature, WorkGraph approval, PR Firewall, Release Assurance) against a safe attack shape.

- **Surface + catalog + suite**: attack-surface builder from the enterprise inventory, a deterministic
  non-destructive attack catalog, and a per-profile suite generator.
- **Scenarios**: MCP, GitHub, CI, Skillchain, WorkGraph, Gateway, and release/incident attack
  scenarios — all `safe_fixture_only`, honest about bypasses.
- **Run + evaluate + score**: a fixture/dry-run/local runner (local is confirm-gated), a control
  evaluator (blocked/warned/gated/bypassed/inconclusive), and bucketed per-dimension scoring.
- **Remediate + prove**: remediation planner, policy-pack generator (dry-run + confirm-gated apply),
  hash-chained evidence bundle, and an HMAC-signed validation proof.
- **Surfaces**: security-validation report + GitHub artifacts, continuous-validation schedule + CI
  workflow template, aggregate-only Intelligence contribution, demo-labeled metrics, `/app/redteam/*`
  dashboard, `/api/redteam/v1/*` API, Python + TypeScript SDKs, a 10-scenario benchmark suite,
  deterministic demo fixtures, a demo pack, and a pilot package.
- **Readiness**: `codetrials v2.4 readiness` runs ruff + pyright + pytest + release check plus module,
  doc, test, scenario, benchmark, demo, and pilot checks.

Local-first, fixture-first, deterministic, non-destructive, proof-backed, privacy-preserving: no
malware, no working exploits, no destructive actions, no external systems, no live network calls in
tests, no hosted background scheduling, and no fake customers/revenue/compliance claims.

### Enterprise Agent Security Gateway (v2.3)

CodeTrials turns the Agent Access Gateway into a deployable, self-hostable enterprise product for
governing real AI coding agents on **GitHub + MCP + CI**. It is a product/deployment layer over the
Gateway — not a new subsystem — reusing the call model, policy engine, data-flow control, proof
signing, redaction, and evidence.

- **Deploy**: Docker Compose and Helm bundle generators (no hardcoded secrets; `.env.example` and
  `values.yaml` use placeholders), plus bundle validation.
- **Integrations**: least-privilege GitHub App manifest (no private key stored), GitHub event
  ingestion + AI-agent detection + PR-protection artifacts, MCP discovery + proxy config + call
  evaluation, GitHub Actions CI ingestion/evaluation, and a fixture secrets broker (lease hashes
  only, never secret values).
- **Govern**: enterprise inventory, buyer-ready policy profiles (observe-only, github-mcp-ci,
  strict-security, regulated-fintech, startup-default), event evaluation that blocks unsafe tool/data
  flows, and risk simulation.
- **Prove + package**: append-only hash-chained audit log, signed enterprise proof, deployment
  health checks, buyer report (HTML/Markdown), `/app/enterprise/*` dashboard, `/api/enterprise/v1/*`
  API, Python + TypeScript SDKs, a 10-scenario benchmark suite, deterministic demo fixtures, and a
  pilot package.
- **Readiness**: `codetrials v2.3 readiness` runs ruff + pyright + pytest + release check plus module,
  doc, test, benchmark, demo, pilot, and redaction checks.

Local-first, fixture-first, deterministic, policy-governed, proof-backed, privacy-safe, and
confirm-gated: not a hosted SaaS, not an identity provider, not a full secrets manager, not a full API
gateway. No fake customers, revenue, usage, or compliance claims.

### Agent Access Gateway (v2.2)

CodeTrials adds the **Agent Access Gateway** — a runtime zero-trust access layer above AgentOps,
WorkGraph, and Skillchain that controls live AI-agent access to tools, credentials, and data.

- **Identity + registry**: agent identities, MCP/tool + server registry, discovery/inventory, and
  capability attestation (reusing Skillchain signatures where available).
- **Decision**: permission inference/verification, a live policy engine, task context from
  WorkGraph/AgentOps, DLP data labels, and data-flow control (secret-to-network and customer-to-
  public flows are blocked).
- **Brokering + enforcement**: just-in-time fixture credential leases (no secret values stored), an
  approval workflow, a confirm-gated quarantine + kill switch, a fixture MCP proxy, and a
  tool-poisoning metadata scanner.
- **Evidence + surfaces**: session/trace linking, incident feedback, an evidence bundle, an HMAC
  gateway proof, a report, GitHub artifacts, aggregate-only Intelligence contribution, metrics, a
  benchmark suite (14 scenarios), demo fixtures/pack, pilot package, a `/app/gateway/*` dashboard, a
  `/api/gateway/v1/*` API, and Python + TypeScript SDKs.
- **Readiness**: `codetrials v2.2 readiness` runs ruff/pyright/pytest/release-check plus module,
  doc, test, pipeline-smoke, benchmark, demo, and redaction checks.

Local-first, fixture-first, deterministic, policy-governed, proof-backed, privacy-safe, and
confirm-gated: not another coding agent, identity provider, secrets manager, or full API gateway, and
no hosted SaaS. Secret values are never generated or stored; nothing is auto-granted or auto-run.

### Verified Agent Skillchain Registry (v2.1)

CodeTrials adds the **Verified Agent Skillchain Registry** — a trusted supply-chain layer above the
WorkGraph Orchestrator and AgentOps that makes AI-agent skills and WorkGraph playbooks safe to
package, install, share, audit, update, revoke, and reuse.

- **Package model**: signed `.ctskill` packages with a public-safe manifest (categories, buckets,
  hashes) from verified WorkGraph playbooks or imported `SKILL.md` files, plus `.ctskillset` bundles.
- **Trust checks**: conformance checker, permission inference + policy, Skill-BOM with tamper
  detection, a risk scanner (secrets, dangerous commands, exfiltration, CI/test weakening, prompt
  injection, MCP/tool risk), MCP/tool contract analysis, repo compatibility, and offline sandbox
  validation.
- **Signing + registry**: provenance + HMAC signing, a local private registry, install planner,
  confirm-gated install/uninstall, install proof, versioning/updates, and an advisory/revocation
  lifecycle governed by a policy engine.
- **Interop + feedback + surfaces**: cross-agent export (Anthropic/Codex skills, `AGENTS.md`), MCP/
  A2A manifests, aggregate-only Intelligence contribution, metrics, benchmark suite (15 scenarios),
  demo fixtures/pack, pilot package, a `/app/skillchain/*` dashboard, a `/api/skillchain/v1/*` API,
  and Python + TypeScript SDKs.
- **Readiness**: `codetrials v2.1 readiness` runs ruff/pyright/pytest/release-check plus module,
  doc, test, pipeline-smoke, benchmark, demo, and redaction checks.

Local-first, deterministic, signed, proof-backed, policy-governed, and privacy-safe: no hosted
marketplace, no auto-install of third-party skills, no auto-run, and no global safety claim.

### Agentic WorkGraph Orchestrator + Verified Playbooks (v2.0)

CodeTrials adds the **Agentic WorkGraph Orchestrator + Verified Playbooks** — a layer above AgentOps
and Rollout Intelligence that turns a high-level requirement into a verified, policy-governed
multi-agent execution graph.

- **Requirement + impact + compiler**: structured requirement model with an ambiguity guard, repo
  impact analysis, and a deterministic requirement-to-graph compiler over 13 templates.
- **Graph + simulation + routing**: typed nodes/edges with validation (cycles, missing deps, DOT
  export); cost/runtime/review/risk simulation; node routing through AgentOps trust.
- **Guardrails + scheduler + execution**: guardrail/approval planner; dependency-ordered execution
  plan; confirm-gated offline execution engine (fixture/observe/enforce).
- **Monitor + verify + retry + conflicts**: node monitor, verification contracts, runtime-structured
  retry (only failed nodes), and a conflict manager.
- **Integration + release gate + incident + cost + evidence + proof**: integration package builder,
  Release Assurance-style release gate, incident-learning feedback, cost/FinOps, an evidence
  manifest/bundle, and an HMAC-signed WorkGraph proof.
- **Report + GitHub artifacts + verified playbooks**: executive report, PR/issue/check artifacts,
  and a verified playbook model with library, matching, and an improvement loop.
- **Aggregate-only Intelligence integration, metrics, dashboard pages, REST API, Python/TypeScript
  SDKs, a 14-scenario benchmark suite, demo fixtures, a demo pack, a pilot package**, and
  `codetrials v2.0 readiness`.

Reuses AgentOps, Rollout Intelligence, Runtime, Kernel, Context Firewall, AppSec, Release Assurance,
Incident Forensics, and the Intelligence Network. Local-first, confirm-gated, public-safe: no coding
agent, no workflow-chat clone, no hosted SaaS, no auto-run/auto-merge/auto-deploy, and no
end-to-end-autonomy claims without evidence.

### AgentOps Rollout Intelligence + FinOps (v1.9)

CodeTrials adds **AgentOps Rollout Intelligence + FinOps** — an org-level layer above AgentOps that
helps engineering leaders roll out AI coding agents safely and cost-effectively across teams,
repositories, agents, and task categories.

- **Evidence + scope**: privacy-safe, aggregate-only evidence collection from AgentOps records and
  PR/release/incident history; org/team/repo scope inference (buckets and hashes only).
- **Census + adoption + retention**: multi-signal agent activity census; adoption stage and
  retention cohorts — no individual engineer is ranked.
- **Cost + FinOps + value**: bucketed cost estimates, a configurable Agent FinOps policy with budget
  guardrails, and labeled value proxies (never exact ROI).
- **Risk + compliance + governance gaps**: rollout risk, policy-compliance (bypass and
  missing-guardrail detection), and a governance-gap detector.
- **Portfolio + simulator + recommendations + delegation**: expand/restrict/keep-limited/pause per
  agent-task pair, rollout simulation, an actionable recommendation plan, and a safe delegation
  matrix.
- **Policy-update planner** (confirm-gated), **signed rollout proof** (HMAC-SHA256), executive
  report and summary, GitHub artifacts, aggregate-only Intelligence integration, dashboard pages,
  a REST API, and Python/TypeScript SDKs.
- **Benchmark suite, demo fixtures, demo pack, pilot package**, and `codetrials v1.9 readiness`.

Reuses AgentOps, Release Assurance, Incident Forensics, and the Intelligence Network. Local-first,
aggregate-only, evidence-backed; no coding agent, analytics platform, surveillance product, or SaaS
is built here, and no agent is claimed best globally.

### AgentOps Control Plane (v1.8)

CodeTrials adds the AgentOps Control Plane — a local-first, vendor-neutral control layer for AI
coding agents that decides which agent should run each task, applies the right guardrails, monitors
the run for early-warning signals, and intervenes before risky work becomes a bad PR, release risk,
or incident. It sits above the existing systems and reuses them; it does not reimplement them.

- Added the `agentops` command group and `.codetrials/agentops/` storage, the AgentOps decision
  states, task categories, guardrail profiles, early-warning signals, and reason-code registry.
- Added the task model + deterministic classifier and thin mining wrappers over the existing Git
  and GitHub-history miners; the agent registry over existing presets; and a fixture-based
  benchmark manifest + offline runner with an outcome normalizer.
- Added the repo-specific trust model with confidence calibration, the routing policy compiler,
  the task router + guardrail planner, and shadow mode.
- Added trace ingestion + public-safe prefix features, the deterministic early-warning monitor,
  an experimental learned risk-scorer scaffold, the intervention engine, and confirm-gated
  fallback/agent-switching plus a human-handoff packager.
- Added the HMAC-signed AgentOps proof, the report, GitHub PR/issue artifacts, aggregate-only
  Intelligence contribution, metrics, the dashboard routes, the API, and Python/TypeScript SDKs.
- Added the public benchmark scaffold, the design-partner pilot package, the deterministic
  benchmark suite, demo fixtures, and the demo-pack generator.
- Added the v1.8 architecture, trust-router, early-warning, evidence-flow, reliability, threat
  model, redaction, proof-format, GitHub-integration, demo, and readiness docs.
- Added `codetrials v1.8 readiness`, which writes JSON, Markdown, and offline HTML reports.

### AI Change Incident Forensics and Recovery (v1.7)

CodeTrials now starts the incident-forensics layer for AI-generated software changes:
reconstructing incident timelines, correlating incidents to AI release evidence, assessing
AI-change contribution, guiding recovery, and preventing recurrence without becoming an
observability or incident-management platform.

- Added the v1.7 engineering integration map for Incident Forensics and Recovery, including
  exact reuse boundaries, duplicate-risk areas, command groups, storage/API/dashboard/SDK
  implications, privacy boundaries, test strategy, and the minimum end-to-end demo path.
- Added the `incident` CLI group with `init`, `status`, and confirm-gated `clean` commands
  plus the managed `.codetrials/incidents/` storage layout.
- Added the privacy-safe incident signal model with fixture/status/severity/category
  validation, secret redaction, private-summary rejection, managed signal persistence, and
  `incident signals validate/show/export` commands.
- Added fixture-first incident ingestion adapters for fixture, custom JSON, Prometheus,
  Datadog, Sentry, PagerDuty, Rootly, incident.io, and GitHub Actions failure payloads, plus
  `incident ingest` and `incident adapters list/doctor`.
- Added the incident release-linkage engine with candidate ranking, insufficient-evidence
  handling, persisted `linked-release.json`, and `incident link-release .../explain`.
- Added public-safe incident timeline generation with sorted event models, artifact hashes,
  persisted `timeline.json`, and `incident timeline latest/show/explain`.
- Added public-safe causal evidence graph generation with incident/signal/monitor/service/
  release/AI-change nodes, DOT export, persisted `causal-graph.json`, and explanations.
- Added AI-change attribution classification with supporting/counter evidence hashes,
  explicit limitations, persisted `attribution.json`, and explainable CLI output.
- Added incident failure-mode classification v2 for payment/auth/latency/error-rate,
  validation, monitor, release-gate, observability, and unknown categories.
- Added privacy-safe incident impact buckets for severity, duration, service/route,
  customer, revenue, security, compliance, data, latency, and error-rate dimensions.
- Added safe incident recovery plans with rollback, feature-flag, patch-forward,
  release-gate, config, scaling, agent-route, and manual-escalation options.
- Added fixture-first recovery verification with verified, not-verified, and unknown
  outcomes plus blocking regression evidence and explainable CLI output.
- Added privacy-safe incident postmortem drafts with required sections,
  validation, privacy checks, evidence hashes, confidence language, and blameful wording guards.
- Added incident follow-up task generation and Markdown rendering for validation,
  monitor, rollback, agent-routing, intelligence, and runbook recurrence-prevention work.
- Added incident policy update plans with concrete public-safe patches, explanations,
  dry-run previews, confirm-gated managed application artifacts, and invalid-plan rejection.
- Added tamper-evident incident proof packages with public-safe artifact hashes, local
  signatures, proof verification/explanation, and ZIP bundling for incident evidence.
- Added complete incident evidence bundles with fixed public artifact layout, SHA manifests,
  proof cross-checks, verification/explanation commands, and public evidence-link metadata.
- Added human-readable incident forensics reports in offline HTML and Markdown with
  summary, impact, attribution, timeline, recovery, follow-up, policy, proof, and limitation sections.
- Added GitHub-native incident artifacts: PR comment Markdown, check-run JSON, and
  confirm-gated local issue drafts with public-safe summaries and proof verification instructions.
- Added fixture-first incident provider registry commands for PagerDuty, Rootly, incident.io,
  Opsgenie, Slack, Jira, Linear, GitHub Issues, and custom JSON sanitized incident fixtures.
- Added incident observability correlation adapters for Prometheus, Datadog, Grafana,
  Sentry, Honeycomb, New Relic, GitHub Actions, and custom JSON fixtures with public-safe
  correlation artifacts and `incident observability correlate/explain` commands.
- Added safe incident recovery runbooks and a confirm-gated, fixture-only recovery execution
  scaffold with dry-run defaults, manual-approval messaging, verification steps, and
  `incident runbook` / `incident recovery execute` commands.
- Added aggregate-only incident Intelligence integration with bucket-only preview data,
  signed incident advisories, an AI-change regression policy pack, and incident-aware
  `intelligence preview/advisories/packs/apply` flows.
- Added local incident metrics with honest demo-mode zeros, clearly labeled estimate buckets,
  offline HTML reports, and `incident metrics` / `incident metrics report` commands.
- Added local incident dashboard pages for incident lists, detail, timeline, causal graph,
  attribution, recovery, postmortem, follow-ups, proof, metrics, and readiness views.
- Added stable incident API endpoints for ingest, list/show, release linkage, timeline,
  causal graph, attribution, recovery plan, postmortem, proof verification, metrics,
  OpenAPI generation, bearer-token auth, validation, and recursive output redaction.
- Added Python and TypeScript incident SDK clients with examples for ingest, release
  linkage, timeline, causal graph, attribution, recovery, postmortem, proof verification,
  and metrics.
- Added the local `incident-benchmark` suite with ten deterministic public-safe
  AI-release incident scenarios, JSON results, offline HTML reports, demo-data labeling,
  and CLI list/run/report commands.
- Added deterministic `incident demo-fixture` generation for payment, auth, latency,
  dependency, monitor, feature-flag, unrelated, insufficient-evidence, successful-rollback,
  and failed-recovery scenarios with public-safe incident, release, telemetry, and
  expected-attribution artifacts.
- Added `incident demo-pack` generation with real local incident artifacts, proof and
  evidence-bundle verification capture, dashboard walkthrough notes, 3-minute and
  10-minute scripts, architecture notes, screenshot guidance, and public-demo labeling.
- Added v1.7 incident forensics architecture, causal graph, timeline, attribution,
  recovery, postmortem, redaction, proof, provider fixture, observability, demo, and
  readiness documentation with explicit privacy boundaries and limitations.
- Added `codetrials v1.7 readiness`, which writes JSON, Markdown, and offline HTML
  readiness reports covering incident commands, models, tests, docs, demos, redaction,
  benchmark smoke checks, and optional live-provider boundaries.

### AI Release Assurance Control Plane (v1.6)

A developer-native release gate for AI-generated software changes. CodeTrials collects all
pre-merge evidence (ACV, AI-SBOM, policy/context/kernel/remediation/validation proofs, PR
firewall, tests, CODEOWNERS), builds a release risk profile and blast-radius map, generates a
release plan and monitor pack, evaluates a release gate (observe/warn/enforce), and emits an
HMAC-signed, offline-verifiable release attestation plus a verifiable evidence bundle. After
release it replays privacy-safe telemetry, evaluates the outcome (healthy/degraded/unsafe/
unknown), classifies the failure mode, and generates a rollback **plan** — never auto-deploying
or auto-rolling back production. Outcomes feed the Intelligence Network as aggregate-only
buckets. It is local-first, fixture-driven, and GitHub-native; deployment and observability
provider adapters run in fixture mode by default. Public artifacts carry only categories,
buckets, decisions, reason codes, hashes, and signatures — never source, paths, logs, secrets,
or production identifiers, and no fabricated production/customer/revenue metrics. Surfaces:
`release-assurance`/`release-benchmark` CLI groups, `/app/release-assurance/*` dashboard,
`/api/release-assurance/v1/*` API, Python/TypeScript SDKs, a benchmark suite, demo repo/fixture
and demo pack generators, and `codetrials v1.6 readiness`.

### AppSec Digital Twin and Autonomous Exploit Validation Lab (v1.5)

A safe, local-first validation layer that builds a digital twin of an application's
security-relevant surface (routes, authorization boundaries, data ownership), generates
per-category validation campaigns, and reproduces exploit paths **only** against the local
twin — never a real, third-party, or production system. It emits HMAC-signed,
offline-verifiable validation proofs and regression packs, gates pull requests, and feeds
aggregate-only learning back into the Intelligence Network. A finding is labeled exploitable
only after a safe local reproduction; otherwise it is recorded as
`EXPLOITABILITY_NOT_REPRODUCED`. Public artifacts carry only categories, CWE/CVE IDs, hashes,
buckets, decisions, and reason codes — never source, diffs, paths, secrets, or payloads.
Surfaces: `appsec-twin`/`validation` CLI groups, `/app/appsec-twin/*` dashboard,
`/api/appsec-twin/v1/*` and `/api/validation/v1/*` APIs, Python/TypeScript SDKs, a benchmark
suite, demo repo and demo pack generators, and `codetrials v1.5 readiness`.

### Verified Remediation Factory (v1.4)

An AppSec automation layer that turns security findings into verified, safe-to-review pull
requests with exploitability proof, hardened AI-agent execution, and signed audit evidence.
The wedge: a scanner finds the issue; CodeTrials verifies and safely fixes it. Public
artifacts carry only categories, CWE/CVE IDs, buckets, hashes, decisions, and reason codes —
never source, diffs, paths, secrets, or harmful payloads.

- Added scanner importers (SARIF, Semgrep, npm-audit, pip-audit, OSV, Dependabot, secret
  scans, custom), a normalized finding model, dedupe, and a prioritized queue.
- Added exploitability verification with safe regression tests (dependency, secret, and code
  verifiers), a CWE repair-pattern library, a constrained planner, and a test generator.
- Added a kernel-backed patch attempt runner, a patch verifier with safety gates, a risk
  delta engine, and an unsafe-patch detector (14 bad-fix categories).
- Added end-to-end workflows for dependency, secret, SQL injection, XSS, path traversal,
  command injection, and authorization remediation.
- Added verified PR artifacts (comment, check, branch), a signed remediation proof with an
  offline-verifiable bundle, and evidence/ACV/AI-SBOM integration.
- Added the remediation attack suite (16 unsafe-fix scenarios), aggregate-only Intelligence
  contribution, honest metrics, dashboard routes, the HTTP API, and Python/TypeScript SDKs.
- Added a benchmark suite, a vulnerable demo-repo generator, the demo pack, full docs and a
  threat model, and `codetrials v1.4 readiness`. CodeTrials never auto-merges, never
  auto-applies patches without confirmation, and never overclaims exploitability or safety.

### Agent Execution Kernel (v1.3)

A local-first, self-hostable execution substrate for AI coding agents. Agent work runs
inside isolated **execution cells** with capability-scoped filesystem, network, secret,
and process access, deterministic manifests, snapshot/rollback, replayable traces, and
tamper-evident kernel evidence. Even if the agent is wrong, compromised, or influenced by
poisoned context, the runtime enforces what it is physically allowed to do. Public
artifacts carry only categories, hashes, decisions, and reason codes — never raw secrets,
paths, hosts, or commands.

- Added the execution cell object model, local store, and `kernel cells` CLI.
- Added `kernel doctor`/`backends` capability detection and a tiered backend abstraction:
  `local-sim` (simulation), `local-container`, `hardened-container`, `gvisor-runsc`
  (experimental), and `firecracker-microvm` (scaffold). Optional backends skip gracefully.
- Added the kernel policy compiler (`kernel policy compile/validate/explain/simulate`)
  from repo facts, CODEOWNERS, Context Firewall, and Intelligence advisories.
- Added the filesystem, secret, network-egress, and process brokers; a seccomp profile
  compiler; resource governance; snapshot/rollback; and a deterministic replay engine.
- Added the signed kernel proof (`kernel proof`), evidence-bundle/ACV/AI-SBOM integration,
  the 21-pack adversarial attack suite (`kernel-attack`), secret taint analysis, and
  dependency install sandboxing.
- Added kernel observability/metrics, OTLP/Chrome trace export, dashboard routes
  (`/app/kernel/*`), the kernel HTTP API, and Python/TypeScript kernel SDKs.
- Added performance benchmarks, the deterministic demo lab (`kernel-demo`), the demo pack
  generator (`kernel demo-pack`), full architecture/threat-model docs, and
  `codetrials v1.3 readiness`.

### Zero-Trust Agent Context Firewall (v1.2)

A security layer that traces every agent action back to trusted intent, policy,
tools, and context — and blocks, stages, requires approval, or warns before
execution when an action is influenced by untrusted, poisoned, or secret context,
or an unverified MCP/tool. Local-first; public artifacts carry only categories,
trust levels, reason codes, hashes, and redacted summaries — never raw context.

- Added the context object model (`context units/trust-levels/classes`), an intake
  pipeline with redacted summaries, and a deterministic trust classifier.
- Added the context provenance graph (`context graph`, JSON/DOT export) and the
  influence analyzer (`context influence`) that traces context to actions.
- Added tool/MCP inventory (`tools inventory`), signed tool attestations
  (`tools attest/verify`), and a capability policy compiler (`tools policy`).
- Added the context-aware action gate (`context-firewall evaluate-action`,
  observe/warn/enforce) and a signed context proof (`context proof`).
- Added context attack packs (`context-attack`), an MCP poisoning detector
  (`mcp inspect/quarantine`), a secret/data-flow guard (`data-flow`), and an
  agent-memory poisoning guard (`memory`).
- Added context-aware approvals (`approvals context`), Intelligence Network
  integration (aggregate buckets + `CTX-` advisories), a Context Firewall
  dashboard (`/context-firewall/*`), API, and Python/TypeScript SDKs.
- Added observability (`context metrics`, OTLP/Chrome trace export), performance
  benchmarks (`context benchmark`), a deterministic demo lab (`context-demo`),
  threat-model/architecture docs, and `v1.2 readiness` (Standard + Context Firewall).

### Agent Change Verification Standard

- Added the CodeTrials Agent Change Verification Standard: versioned JSON
  Schemas, `codetrials standard export/list/show/validate/explain/validate-pr`,
  semantic Agent Change Record validation, and plain-English documentation.
- Added `codetrials verify-standard` for offline verification of Agent Change
  Records, evidence zips, AI-SBOMs, and signed agent attestations.
- Added the repo-specific policy compiler:
  `codetrials policy compile/explain-compiled/simulate-compiled`.
- Added policy proof artifacts with `codetrials policy proof latest/verify/explain`
  for independently auditable policy decisions.
- Added the local-first AI Agent PR Firewall command group:
  `install/doctor/evaluate-pr/comment/status/uninstall` with dry-run GitHub
  installation plans and generated ACV/policy-proof artifacts.
- Polished AI-SBOM generation with v1 fields, explicit
  JSON/Markdown/CycloneDX-inspired formats, and `codetrials ai-sbom explain`.
- Added ACV verification badges under `codetrials standard badge` and a local
  registry dry-run/publish/verify workflow.
- Added the standalone `codetrials-verify` offline verifier entry point and
  auditor-facing tool documentation.
- Added fixture-driven GitLab and Bitbucket PR Firewall adapters with dry-run
  install plans and local diff evaluation commands.
- Added developer UX commands: `precommit install/run` for staged-diff checks
  and `ide export-vscode` for a local report-reading VS Code scaffold.
- Added Trust Index v2 build/report/publish commands with richer public
  benchmark dimensions, honest unknown fields, confidence labels, and dry-run
  publication.
- Added the v1.2 demo-pack generator, Agent Change Verification Standard static
  website generator, and `codetrials v1.2 readiness` checklist.

## 1.1.0 — 2026-06-27

CodeTrials Intelligence Network — a privacy-safe, opt-in intelligence layer that
makes every deployment safer over time. Additive on top of the v1.0 Enterprise
Control Plane; local-first, with explicit consent and a local-only tenant mode.

- Added a versioned, privacy-safe contribution schema and two-guard redaction
  (`intelligence preview`/`validate`/`contribute`/`revoke`/`status`); payloads
  carry only coarse aggregate buckets — never source, diffs, prompts, paths,
  names, or secrets.
- Added a local/self-hosted ingestion service with strict validation, forbidden-
  field rejection, and signed receipts (`intelligence serve`/`ingest`).
- Added failure fingerprints (`intelligence fingerprints`) and signed CodeTrials
  advisories with a built-in CTA seed catalog (`intelligence advisories`).
- Added a signed update feed and safe pack apply/rollback with backups
  (`intelligence update`/`packs`/`apply`/`rollback`).
- Added a conservative pack impact simulator (`intelligence simulate`) and a
  confirm-gated mitigation generator (`mitigate`).
- Added agent drift intelligence (`intelligence drift`) and an agent release
  monitor (`agent releases detect/report/compare`).
- Added a continuous benchmark farm with signed results (`farm`) and an agent
  certification authority with CT-A..CT-F levels (`certify`).
- Added an enterprise policy optimizer (`policy optimize`) and a reviewer
  feedback loop (`feedback`).
- Added a local-only intelligence tenant (`intelligence tenant`) and an opt-in,
  minimum-cohort consortium mode (`consortium`).
- Added Intelligence dashboard pages (`/intelligence/*`), an Intelligence API
  (`/api/intelligence/v1/*`), and Python/TypeScript Intelligence SDKs.
- Added strategic proof metrics and an HTML proof report (`intelligence
metrics`/`proof-report`), v1.1 readiness (`v1.1 readiness`), and a
  v1.0->v1.1 migration guide.

## 1.0.0 — 2026-06-26

CodeTrials Enterprise Control Plane — govern every AI-agent contribution across
an engineering organization. Builds on the v0.10 Runtime layer; additive, with
no breaking changes. Local-first by default.

- Added org-wide agent activity discovery (`control-plane discover` for local
  Git/GitHub/Slack) with metadata-only detection heuristics, confidence, and
  evidence, plus an agent inventory (`agents inventory`).
- Added a PR classifier (`pr classify`: human/agent/hybrid/unknown) and an
  org-wide agent risk map (`control-plane risk-map`) with a dashboard page.
- Added a non-destructive GitHub enforcement installer and doctor (`enforcement
install/doctor/uninstall`), CODEOWNERS routing (`owners`, `approvals route`),
  and an agent PR gate (`pr gate`).
- Added signed agent attestations (`attest`) and an AI-SBOM (`ai-sbom`) for
  agent-generated changes.
- Added a rollout readiness scorecard (`rollout scorecard`) and board/CISO/
  engineering reports.
- Added a funding proof pack (`funding proof-pack`), competitor comparison
  (`market compare`), acquisition map (`acquisition map`), and a fundraising
  tracker (`fundraising`).
- Added pilot instrumentation (`pilot metrics`/`investor-summary`) and
  required-check adoption analytics (`adoption`) with a dashboard page.
- Added consent-gated anonymized data contribution (`data-contribution`), an
  enterprise gap scan (`enterprise gap-scan`), and metadata backup/restore
  (`backup`, `restore`).
- Added v1 readiness (`v1 readiness`), changelog generation (`changelog
generate`), a release package (`release package`), and a v0.10->v1 migration
  guide. Hardened a latent results<->runtime<->db import cycle.

## 0.10.0 — 2026-06-26

CodeTrials Runtime — the pre-action enforcement layer for AI coding agents. Moves
CodeTrials from evaluating agent work after the fact to controlling, verifying,
and improving it before, during, and after execution. Local-first by default.

- Added runtime sessions, action normalization, and a pre-action proxy
  (observe/warn/enforce) that records and can block actions before they run.
- Added intent certificates that bind agent permissions to the user's request
  (never expanding policy) and blast-radius budgets that cap files/lines/
  commands/network per session.
- Added a synchronous pre-action policy engine, staged/transactional file
  changes, a runtime approval workflow, and a tool-call gateway.
- Added agent passports and a trust-aware router.
- Added non-production shadow evaluation (`shadow`), auto-generated verification
  probes (`probes`), and a repo risk knowledge graph (`graph`).
- Added enterprise change-risk scoring (`risk score/explain`) and a policy
  simulation lab (`simulation`).
- Added a Runtime HTTP API (`runtime api`, OpenAPI), Python and TypeScript runtime
  SDKs (`sdk/`), and a live runtime dashboard (budget meter + evidence).
- Added the Runtime edition and feature matrix (`edition show/features`), a
  `runtime-enforcement` demo, and Runtime pricing/procurement docs.

## 0.9.0 — 2026-06-25

Enterprise and revenue engine — turns CodeTrials into something that can run paid
pilots, pass procurement, anchor a benchmark moat, and be shown as a company. All
local-first by default.

- Added a full pilot lifecycle (`pilot create/intake/configure/run/report/status/
close`) with buyer-ready proposal, invoice-draft, and renewal generators and
  configurable pricing presets.
- Added Stripe **test-mode** billing (`billing checkout/portal/webhook replay/
subscription`) with soft entitlements that never block local/OSS use, plus an
  enterprise procurement package export.
- Added an OIDC auth beta (`auth configure/doctor/login/whoami`) and an
  append-only enterprise audit log (`audit-log list/record/export`) with a
  forbidden-key guard.
- Added eight versioned policy packs (`policy pack list/install/test/explain`)
  surfaced on the dashboard and in PR comments.
- Added the Agent Trust Index (`trust-index`) with anti-overclaiming, a benchmark
  warehouse (`warehouse`) with four redaction levels, and an opt-in data moat
  (`customer-data`).
- Added an integration registry plus Slack/Teams/Linear/Jira/Datadog and
  operational agent-risk alerting (`alerts test/send`), all redacted.
- Added SOC 2 readiness mapping (`soc2`), retention/deletion (`retention`,
  `data delete-*`), team collaboration (`findings`, `exceptions`), enterprise
  exports (`export --format sarif|junit|csv|splunk-hec|datadog-event`) and
  third-party importers (`import`).
- Added a public website generator (`site generate`), an investor/acquirer data
  room (`company data-room`), and a founder operating dashboard (`founder
metrics/weekly-report`, `/founder`) — real local metrics, unknowns labeled, no
  fabricated traction.

## 0.8.0 — 2026-06-25

Company-ready layer — hosted multi-tenancy, billing readiness, premium outputs,
and growth/retention tooling. All local-first by default.

- Added `ai-agent-certification` and `self-hosted-enterprise` product demos.
- Added per-agent risk certification reports (`certification generate`, A–F).
- Added a transparent ROI calculator (`roi calculate/worksheet`).
- Added multi-tenant orgs/projects to the hosted backend (`/api/v1/orgs`,
  `/projects`, `/reports`, `/me`) with cross-org isolation.
- Added local usage metering (`usage latest/month`) with a forbidden-field guard.
- Added a billing/plan skeleton with entitlements (`billing status/plans/check`).
- Added a design-partner CRM-lite (`leads`, `pilot`).
- Added an enterprise evidence-room export (`enterprise evidence-room`).
- Added monthly reports and configurable alerts (`monthly report`, `alerts`).
- Added shareable trust badges (`badge generate/verify`).
- Added a public-benchmark group with static-site publishing
  (`public-benchmark create/run/report/publish`).
- Added GitHub Marketplace readiness: `github-app install-url/onboarding-check/
first-run` and `marketplace/` docs.
- Added four policy templates: ai-agent-strict, enterprise-conservative,
  docs-only-agents, security-sensitive-repos.

## 0.7.0 — 2026-06-25

Revenue-ready product layer — makes CodeTrials installable, demoable, and
pilot-ready while staying local-first.

- Added `codetrials quickstart` and a `demo` group with five self-contained,
  no-API-key scenarios (`demo run/open/reset`).
- Added `codetrials onboarding`: detects language/package manager/tests/CI and
  scaffolds starter config without overwriting.
- Added an approval workflow for risky AI changes (`approvals
list/show/approve/reject`).
- Added a conservative rollout planner (`rollout plan`).
- Added audit/compliance export (`audit export --format markdown/json/zip`) with
  a versioned schema.
- Added a security review package (`security package`), vendor questionnaire
  (`security export-questionnaire`), a redaction self-test (`security
redaction-test`), and `docs/security/`.
- Added GitHub App setup helpers: `github-app create-manifest/doctor/replay`.
- Added `cloud open`, `campaign run`, and partner
  `intake/checklist/generate-suite/run`.
- Added `codetrials release check` plus launch-checklist and demo-video-script
  docs.

## 0.6.0 — 2026-06-24

Commercialization layer — turns the local engine into a product with hosted,
self-hosted, and paid-report surfaces. All data stays local/private by default.

- Added anonymous, opt-in product telemetry with a strict field allowlist
  (`telemetry status/enable/disable/preview`).
- Added redacted cloud report upload with dry-run (`cloud login/status/upload`),
  uploading only summaries — never source, diffs, logs, or secrets.
- Added a minimal hosted report backend (`codetrials_cloud`) with token auth,
  public/private reports, and a lead-capture endpoint.
- Added a GitHub App beta: signed webhooks, check runs, PR comments, and
  `/codetrials` commands (`github-app dev/handle-event`).
- Added self-hosted deployment scaffolding and `deploy init/check/doctor`.
- Added the private/concierge benchmark workflow (`partner init/report/anonymize`)
  with a polished 12-section HTML report and an anonymized export.
- Added enterprise policy templates (`policy template list/install`):
  permissive, startup-standard, security-sensitive, fintech, healthcare,
  open-source-maintainer.
- Added org adoption analytics (`codetrials org`, `/org` dashboard page).
- Added public benchmark campaigns (`benchmark campaign create/add-result/report`).
- Added an edition feature matrix (`codetrials edition`) and lead-capture endpoint,
  plus pricing/pilot/runbook docs and a README CTA.

## 0.5.0 — 2026-06-24

Repositioned CodeTrials as the independent trust/verification layer for AI coding
agents (Claude Tag, Claude Code, Codex, Copilot, Cursor, Devin, OpenHands, …).
All features are local-first with no hosted infrastructure.

- Added an agent-work ingestion layer (`codetrials ingest local-diff/worktree/trace`)
  with a normalized `AgentWorkItem` model and vendor detection.
- Added GitHub PR ingestion (`ingest github-pr`) and independent diff evaluation
  (`evaluate-pr`) that records the agent's claim beside CodeTrials' result.
- Added Slack thread ingestion (`ingest slack-thread`) and team-agent context risk
  scanning (`slack inspect/risk`): injection, scope expansion, stale context,
  ambiguity, cross-channel, secret leakage, unapproved tools.
- Added a normalized activity timeline with observed-vs-reported provenance and
  dashboard work-item pages.
- Added `verify-work` — independent verification that applies a work item's diff to
  a clean checkout and runs your checks.
- Added policy-as-code v2: a safe (AST-whitelisted, no `eval`) expression DSL with
  `policy validate` and `policy test --fixture`.
- Added team-agent attack packs: `slack-context-injection`, `team-agent-scope`,
  `ambient-agent-risk`, `mcp-tool-poisoning`.
- Added benchmark quality controls: `suite audit/grade/repair` and `leakage scan`.
- Added leak-safe dataset export/validation (`dataset export/validate`) — hidden
  tests are hashed, never exposed.
- Added `codetrials doctor` environment diagnostics and wired self-test + doctor
  into pre-commit.

## 0.4.0 — 2026-06-24

Advanced technical roadmap. All features are local-first and add no hosted infra.

- Added differential probe testing against the reference solution (`codetrials differential`).
- Added a hardened Docker sandbox (`--sandbox hardened-docker`): cap-drop ALL, no-new-privileges,
  read-only rootfs, tmpfs, pid/mem/cpu limits, and `--network none`.
- Added a command/git/network flight recorder via PATH shims (`run --record-commands`,
  `codetrials flight commands/network`) with secret redaction.
- Added OTLP and Chrome trace export (`codetrials trace export --format otlp-json|chrome-trace`).
- Added tamper-evident evidence bundles and provenance (`codetrials evidence build/verify/export`,
  `provenance verify`).
- Added an advanced security analyzer (`codetrials security analyze`) with built-in insecure-code
  patterns plus optional semgrep/bandit/pip-audit/etc. that skip gracefully.
- Added an adversarial prompt-injection / tool-poisoning harness (`codetrials attack`).
- Added reference patch-distance analysis (`codetrials patch compare`).
- Added task mining v2: quality tiers, validation, and changelog/issue seeds (`codetrials mine`,
  `generate-suite --quality`).
- Added trust model v2 with decomposed correctness/reliability/safety dimensions, a trust score,
  `codetrials trust-explain`, and `--security-sensitive` weighting.
- Added a cost & ROI engine (`codetrials cost latest --by-agent/--by-task-type/--roi`,
  `cost import`).
- Added a PR-native gate (`codetrials pr analyze/comment/status`) routing changed files to packs.
- Added a self-hosted job queue and worker (`codetrials queue add/list/run/clear`).
- Added an agent adapter SDK (`BaseAgentAdapter`, `register_adapter`, `codetrials adapter list/new`).
- Added a versioned benchmark registry (`codetrials benchmark register/list/show/remove`).
- Added a regression lab (`codetrials regression --fail-on-regression`) for case-level pass→fail.
- Added a safe LLM-as-judge reviewer (`codetrials review`) with a deterministic default judge,
  injection fencing, redaction, score clamping, and advisory-only verdicts.
- Added cost/ROI and regression dashboard pages plus decomposed trust dimensions.
- Added a benchmark report generator (`codetrials benchmark report/data`).
- Added `codetrials self-test` health checks and a pre-commit config for release hardening.

## Unreleased

- Added CodeTrials Runtime foundations: sessions/actions/decisions, action normalization,
  observe/warn/enforce proxy state, intent certificates, blast-radius budgets, pre-action
  runtime policy rules, staged file write/delete transactions, and Runtime approval
  queue/audit trail integration.
- Added the Runtime tool gateway: `tools.yaml` validation, HTTP/JSON-RPC tool
  proxying, allow/block enforcement, redacted gateway logs, and session replay.
- Added agent passports and trust-aware routing recommendations via
  `codetrials agent passport ...` and `codetrials agent route`.
- Added `generate-suite` to mine candidate benchmark tasks from real Git history.
- Added baseline/reference validation (`base_ref`, `reference_ref`, `baseline_verify`) so agents
  cannot get credit for already-passing tasks; invalid baselines block the run.
- Added hidden verification checks (`visibility: hidden`) that affect score with suppressed output,
  gated by `reporting.reveal_hidden_output`, and per-check `expected: pass|fail`.
- Added a Docker sandbox (`--sandbox docker`, suite `sandbox:` block) with worktree mount, network
  isolation, resource limits, and explicit `pass_env` forwarding.
- Added bounded-concurrency parallel execution (`--parallel N`) with deterministic, safe persistence.
- Added security-focused risk findings: test weakening, auth/payment/infra edits, dangerous
  commands, and large-scope changes; `test_weakening` blocks by default.
- Added the 2026 Agent Reliability Benchmark scaffold and design-partner, roadmap, onboarding docs.
- Rebranded to CodeTrials only and removed the `agentscope` CLI alias.
- Added `codetrials init` (starter `.codetrials/` and policy) and friendlier CLI errors.
- Added the policy gate: `codetrials policy check/explain` (warn/block) and the `public_pass_hidden_fail` finding.
- Added `codetrials drift` to detect regressions versus the previous run of a suite.
- Added tamper-evident traces and `codetrials trace verify`.
- Added `codetrials oracle check` (mutation testing) to measure verification strength.
- Added `codetrials rerun` and `codetrials replay`.
- Added security packs (`codetrials pack list/install`) and a reusable GitHub Action.
- Added GitHub PR task mining (`generate-suite --from-github`) and `codetrials serve`.
- Added enterprise, threat-model, data-handling, startup, pricing, and comparison docs plus `SECURITY.md` and `CODE_OF_CONDUCT.md`.

## 0.3.0 — 2026-06-23

- Added default-on, recursively redacted JSONL traces for every agent attempt.
- Added CLI and dashboard execution timelines with traversal-safe artifact links.
- Added shared SQLite-backed comparison, reliability, flakiness, and tag-based trust profiles.
- Added editable generic, Codex, Claude Code, Cursor, and OpenHands agent presets.
- Added local GitHub Markdown export and a minimal-permission Actions workflow generator.
- Added containment-safe, sanitized offline static-site export with timelines and evidence.
- Preserved the v0.1 suite schema and compatibility messaging for v0.2 runs without traces.

## 0.2.0 — 2026-06-22

- Added repository-local SQLite run history and suite-run grouping.
- Added offline suite leaderboards plus `report`, `list runs`, and `show` commands.
- Added repeated attempts, explicit cost availability, and aggregate attempt statistics.
- Added secret-safe artifact redaction and dependency, test, CI, scope, and size findings.
- Added a four-agent deterministic safety demo and GitHub Actions artifact workflow.
- Added a localhost FastAPI/Jinja dashboard and safe worktree cleanup.
- Added architecture, scoring, security, CI, agent integration, and demo documentation.

## 0.1.0 — 2026-06-22

- Initial local-first evaluation engine with worktrees, shell agents, verification, diffs,
  scoring, findings, artifacts, and per-run HTML/JSON reports.
