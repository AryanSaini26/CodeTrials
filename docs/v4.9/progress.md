# CodeTrials v4.9 progress

## Phase 0 — repository audit and transaction architecture

- [x] 001 Audit existing runtime staging, rollback planning, Action Permits, Decision Receipts,
  replay ledgers, continuous contracts, Signals, Attestation, MCP/A2A tasks, GitHub/CI integration,
  incident recovery, journals, and constrained plan models.
- [x] 002 Add the ownership, reuse, compatibility, privacy, and test integration map.
- [x] 003 Define the transaction product vocabulary and security-focused scope.
- [x] 004 Define the honest per-effect guarantee model.
- [x] 005 Document the partial-release, reconciliation, compensation, and manual-recovery
  north-star scenario.

## Remaining phases

## Phase 1 — transaction foundation

- [x] 006 Add the `transactions` CLI group.
- [x] 007 Add contained managed transaction storage with atomic public writes.
- [x] 008 Add fixture, native/backend, gateway, multi-agent, sample, and production-disabled
  configuration profiles.
- [x] 009 Add fail-closed transaction and step state machines.
- [x] 010 Add the stable transaction reason-code registry.
- [x] 011 Add initialization, cleanup confirmation, containment, symlink, retention, and privacy
  tests.

## Phase 2 — Transaction Intent and Plan compiler

- [x] 012 Define source-free Transaction Intent v1.
- [x] 013 Bind intents to existing authority envelopes and Passport verification evidence.
- [x] 014 Define Transaction Plan v1 with bounded retries, branches, approvals, and recovery fields.
- [x] 015 Add a deterministic compiler that cannot invent capabilities or resource authority.
- [x] 016 Add cycle, reachability, compensation, irreversible-order, resource-conflict,
  approval-boundary, retry, and guarantee validation.
- [x] 017 Add canonical plan freezing and existing-provider signing.
- [x] 018 Add semantic plan comparison, supersession, and approval invalidation.

## Phase 3 — Side-Effect Contracts and participant capabilities

- [x] 019 Define Side-Effect Contract v1.
- [x] 020 Add deterministic, conservative effect classification.
- [x] 021 Define Participant Capability Manifest v1.
- [x] 022 Add a fail-closed participant registry and compatibility queries.
- [x] 023 Add declaration and fixture discovery adapters; declarations remain untrusted.
- [x] 024 Add participant health and operation/guarantee compatibility checks.
- [x] 025 Add deterministic participant conformance reports.

## Phase 4 — preconditions, reservations, leases, and fencing

- [x] 026 Define Resource Precondition v1 for all required version/state categories.
- [x] 027 Add source-free precondition capture and exact verification.
- [x] 028 Define Reservation v1.
- [x] 029 Add explicit requested/active/consumed/released/expired/invalid lifecycle enforcement.
- [x] 030 Add lease issuance and renewal within reservation bounds.
- [x] 031 Add monotonically increasing fencing tokens and stale-coordinator rejection.
- [x] 032 Add concurrent resource reservation conflict detection.
- [x] 033 Add wait-graph deadlock and lease-expiration tests.

## Phase 5 — durable Transaction Journal

- [x] 034 Define all required transaction journal event types.
- [x] 035 Add exclusive-writer append-and-fsync JSONL storage.
- [x] 036 Add sequence, duplicate-ID, transaction-binding, and hash-chain verification.
- [x] 037 Add journal-head-bound durable snapshots.
- [x] 038 Add deterministic replay from stored decisions with zero LLM calls.
- [x] 039 Add fail-closed coordinator crash recovery planning.
- [x] 040 Add non-destructive compaction records that preserve verification history.
- [x] 041 Add corrupted-line detection and operator-confirmed recovery guidance.

## Phase 6 — idempotency and effect deduplication

- [x] 042 Add deterministic fingerprints bound to transaction, step, participant, operation,
  resource, arguments hash, and plan version.
- [x] 043 Add participant inbox deduplication.
- [x] 044 Add a transactional outbox state machine.
- [x] 045 Return only verified, unexpired cached original results for safe duplicates.
- [x] 046 Add bounded idempotency retention and result expiry.
- [x] 047 Add duplicate and same-operation/different-payload detection.
- [x] 048 Classify guarantees only from conformant observed participant primitives.

## Phase 7 — prepare, commit, and abort protocols

- [x] 049 Define the participant prepare protocol and explicit unsupported result.
- [x] 050 Define transaction-bound commit requests and outcomes.
- [x] 051 Define abort requests and results.
- [x] 052 Add deterministic coordinator prepare execution.
- [x] 053 Add dependency batches, safe parallel groups, irreversible-last order, and human barriers.
- [x] 054 Enforce prepare-token expiry.
- [x] 055 Detect mixed and incomplete partial commits.
- [x] 056 Add fail-closed finalization rules for success, abort, uncertainty, and manual recovery.

## Phase 8 — saga compensation and recovery

- [x] 057 Define Compensation Contract v1.
- [x] 058 Compile compensation plans from committed effects.
- [x] 059 Add participant-based compensation execution.
- [x] 060 Respect original dependencies and explicit constraints instead of assuming reversal.
- [x] 061 Add deterministic compensation idempotency keys and successful-result reuse.
- [x] 062 Add explicit partial, expired, approval-missing, and failed compensation states.
- [x] 063 Add source-free manual recovery packages for residual and irreversible state.
- [x] 064 Add signed Compensation Receipts and residual-state verification.

## Phase 9 — invariants and irreversible boundaries

- [x] 065 Define Transaction Invariant v1 and the required source-free examples.
- [x] 066 Add a deterministic declarative invariant compiler.
- [x] 067 Evaluate invariants before prepare/commit/finalization and after commit/compensation.
- [x] 068 Add step, mutation, resource, network, financial-authority, and time budgets.
- [x] 069 Add fail-closed irreversible-action gates.
- [x] 070 Add signed approvals bound to scope, approver, plan, steps, expiry, and conditions.
- [x] 071 Reject approval reuse after plan changes.

## Phase 10 — unknown-outcome reconciliation

- [x] 072 Define every required reconciliation outcome category.
- [x] 073 Add a participant reconciliation probe protocol and deterministic fixture.
- [x] 074 Add a conservative reconciliation decision engine.
- [x] 075 Block unsafe retry until the possible effect is reconciled.
- [x] 076 Generate deterministic source-free repair actions.
- [x] 077 Generate signed Reconciliation Records.
- [x] 078 Add operator resolution and a contained reconciliation CLI workflow.

## Phase 11 — multi-agent transaction coordination

- [x] 079 Define Transaction Delegation Records with narrowed authority and return contracts.
- [x] 080 Add bounded parent-linked sub-transactions.
- [x] 081 Add all-required, quorum, first-valid, optional, and human-selected joins.
- [x] 082 Add dependency-aware nested compensation ordering.
- [x] 083 Reject authority or resource expansion across delegation.
- [x] 084 Detect duplicate, resource, final-state, and circular multi-agent conflicts.
- [x] 085 Generate signed combined transaction receipt chains.

## Phase 12 — protocol and participant adapters

- [x] 086 Add the optional additive MCP transaction extension.
- [x] 087 Add MCP state-handle compatibility.
- [x] 088 Add MCP long-running transaction task compatibility.
- [x] 089 Add parent/sub-transaction A2A task bindings.
- [x] 090 Add conditional, idempotent, non-redirecting HTTP participant requests.
- [x] 091 Add dry-run GitHub branch/PR/check/merge/revert previews with SHA preconditions.
- [x] 092 Add fixture CI and deployment preview adapters.
- [x] 093 Add fixture SQL CAS, inbox/outbox, and reconciliation primitives.
- [x] 094 Add object-store ETag and generation preconditions.
- [x] 095 Add message IDs, producer/consumer deduplication, outbox, and confirmation.

## Phase 13 — durable execution backends and telemetry

- [x] 096 Define the scheduling/recovery backend boundary and CodeTrials semantic ownership.
- [x] 097 Add the idempotent native local fixture backend.
- [x] 098 Map workflow identity, activity fingerprints, signals, queries, retries,
  continue-as-new, and search attributes for Temporal.
- [x] 099 Map Restate workflow identity while preserving participant-dependent guarantees.
- [x] 100 Map DBOS durable workflows, queues, and Postgres requirements.
- [x] 101 Import/export Serverless Workflow with explicit semantic gaps.
- [x] 102 Export source-free transaction CloudEvents.
- [x] 103 Export source-free OpenTelemetry-style spans for all required lifecycle stages.

## Phase 14 — transaction-bound permits and receipts

- [x] 104 Add optional transaction, plan, step, participant, resource, fingerprint,
  precondition, fencing-token, and expiry Action Permit bindings.
- [x] 105 Reuse optional attested-runtime identity bindings for transaction permits.
- [x] 106 Generate signed Step Execution Receipts.
- [x] 107 Generate signed Prepare Receipts.
- [x] 108 Generate signed Commit Receipts.
- [x] 109 Generate Transaction Outcome Receipt v1 with every required evidence binding.
- [x] 110 Verify all transaction receipts offline.
- [x] 111 Export signed source-free receipt bundles.
- [x] 112 Detect receipt-chain truncation, substitution, and signature tampering.

## Phase 15 — chaos, conformance, performance, and recovery

- [x] 113 Add all ten transaction fault-injection points.
- [x] 114 Add all 14 required chaos scenarios.
- [x] 115 Add all 11 required adversarial scenarios.
- [x] 116 Add all nine transaction conformance suites and CLI runners.
- [x] 117 Add Python, TypeScript, and standalone-verifier golden-vector contracts.
- [x] 118 Measure all nine required transaction primitives.
- [x] 119 Add reliability and fail-closed recovery assertions.
- [x] 120 Add comprehensive source-free privacy conformance.

## Phase 16 — API, SDKs, frontend, pilot, and readiness

- [x] 121 Add all 14 source-free Transaction API areas.
- [x] 122 Add the no-network Python `TransactionsClient`.
- [x] 123 Add the matching TypeScript `TransactionsClient` and shared golden contract.
- [x] 124 Extend the standalone verifier for all required transaction artifacts.
- [x] 125 Add the 12 focused transaction frontend routes.
- [x] 126 Add the ten-component, external-mutation-disabled pilot appliance.
- [x] 127 Package the recommended assessment, pilot, gateway, and vendor SDK offers.
- [x] 128 Add technical and human-commercial v4.9 readiness without overclaiming.
- [x] 129 Complete fixtures, demos, documentation, migration guidance, and release verification.

All 129 v4.9 tickets are implemented. v5.0 is not started.
