# CodeTrials v4.9 integration map

## Purpose

v4.9 adds a transaction-integrity layer for approved, multi-step agent operations. It freezes an
authorized plan, coordinates participant-specific safety primitives, records every state
transition, reconciles uncertain effects, and produces verifiable outcome evidence. It is not a
generic workflow engine, distributed database, message broker, payment system, or global ACID
implementation.

## Existing capability audit

| Proposed capability | Existing owner | Reuse path | Required extension | Duplicate or compatibility risk | Privacy boundary | Test ownership |
| --- | --- | --- | --- | --- | --- | --- |
| Agent intent and runtime staging | `runtime.intent`, `runtime.staging`, `runtime.sessions` | Normalize the goal and stage fixture/local effects through the existing runtime boundary | Add typed transaction intent and step-aware staging metadata | A second executor could bypass runtime safety; transaction coordination must call adapters, not raw mutation helpers | Goal category, hashes, and anonymous identifiers only | transaction intent and coordinator tests |
| Authority and Passport evidence | `exchange.authority`, `exchange.passport_v2` | Verify existing authority and Passport evidence before plan compilation | Bind intent, plan, delegation, and transaction IDs without inventing authority | Transaction compilation must never broaden an authority envelope | Authority categories and hashes only | intent/authority and delegation tests |
| Action Permits | `exchange.permits_v2`, `exchange.replay` | Extend the existing optional-claims map and replay ledger | Add transaction, plan, step, participant, resource, idempotency, precondition, fencing, and expiry claims | A new token would split enforcement and replay semantics | Claims are anonymous IDs, hashes, categories, and expiry | transaction permit tests plus exchange regression tests |
| Decision and execution receipts | `exchange.receipts_v2`, `exchange.envelope`, `exchange.signing`, `attestation.receipts` | Reuse typed signed envelopes, canonical serialization, and verification | Add typed step, prepare, commit, compensation, reconciliation, and outcome payloads | New signing code or detached evidence stores could permit substitution | No raw action, input, output, source, log, URL, or customer data | receipt and standalone-verifier tests |
| Runtime identity | `attestation.identity`, `attestation.integrations.runtime` | Verify an existing attested workload identity when policy requires it | Bind permit and receipt claims to the runtime identity hash | Fixture/software evidence must never be labelled hardware-backed | Runtime and manifest hashes, provider category, status | permit/runtime-binding tests |
| Gateway admission | `gateway.enforcement`, `gateway.policy`, `gateway.pipeline` | Apply the most restrictive existing admission decision at each protected effect | Supply frozen-plan and transaction context to protected calls | Direct participant calls could bypass gateway admission | Action/resource hashes and reason codes | gateway integration tests |
| Policy and invariants | `policy`, `exchange.policy_v2`, `runtime.policy` | Compile transaction invariants to deterministic existing policy inputs where compatible | Add lifecycle checkpoints, budget limits, and irreversible-boundary evaluation | Must not create a general workflow language or silently downgrade unsupported policy | Categories, counts, buckets, hashes, reason codes | invariant and approval tests |
| Replay protection and idempotency | `exchange.replay`, existing atomic-store patterns | Reuse replay-ledger atomicity and canonical hashing | Add transaction fingerprints, participant inbox, outbox, and verified result cache | Permit replay is not the same as effect deduplication; scopes remain distinct | Fingerprints and result hashes only | idempotency and recovery tests |
| Signals | `signals.events`, `signals.generator`, `signals.storage` | Emit normalized source-free transaction lifecycle and failure events | Add transaction state, uncertainty, reconciliation, and recovery categories | Signal delivery must not become transaction source of truth | Anonymous IDs, states, reason codes, duration/retry buckets | telemetry tests |
| Incident recovery | `incident.timeline`, `incident.recovery`, `incident.evidence_bundle` | Project failed/uncertain journal history into operator recovery evidence | Add manual-recovery packages and resolution records | Incident tooling cannot convert uncertainty into success | Source-free event chronology and evidence hashes | reconciliation/recovery tests |
| Release and rollback planning | `release_assurance.plan`, `release_assurance.rollback`, `runtime.staging` | Reuse safe release and rollback-plan semantics for fixture release participants | Compile dependency-aware compensation contracts | Existing rollback helpers are plans only and must not be represented as executed effects | Categories and hashes only | compensation and release-adapter tests |
| MCP tools and tasks | `exchange.mcp_adapter`, `mcp_trust`, gateway MCP handling | Add optional transaction metadata above core MCP | Bind task/state handles, prepare/commit/compensation requests, and step receipts | Must not claim MCP supplies cross-tool transactions or modify core MCP | Transaction metadata and digests only | MCP extension tests |
| A2A tasks and delegation | existing A2A gateway/exchange integration | Bind A2A tasks to parent or sub-transactions | Add narrowed delegation record, joins, and receipt-chain return contract | Agent delegation must not expand authority | Anonymous agent/category identifiers and hashes | multi-agent and A2A tests |
| GitHub and CI | `exchange.github_adapter`, `live.ci`, release-assurance fixtures | Reuse dry-run/fixture integration seams and SHA preconditions | Add transactional participant manifests and reconciliation probes | No automated merge, deploy, or production mutation in tests | Repository/path names excluded; SHA and operation hashes allowed | protocol adapter tests |
| Durable execution | runtime session/store patterns | Keep native backend deterministic and local | Add optional Temporal, Restate, DBOS, and Serverless Workflow adapters | CodeTrials owns semantics/evidence; backends own scheduling/recovery | Backend category, workflow hash, state | backend contract tests |
| Storage and journals | managed atomic-store helpers across `attestation.storage`, `exchange.store`, `signals.storage` | Reuse containment, symlink rejection, canonical JSON, and atomic replacement | Add append-only hash-chained journal, snapshots, retention, and compaction proofs | Journal events, not snapshots or traces, remain the source of truth | Only source-free allowed fields may enter public journal artifacts | storage, integrity, replay, privacy tests |
| APIs, SDKs, verifier, frontend | existing local APIs, Python/TypeScript SDKs, `external_verify`, frontend route conventions | Extend existing local, source-free surfaces | Add transaction resources and focused technical projections | No broad workflow builder or raw participant payload browser | Public projections only | API/SDK/verifier/frontend tests |
| Commercial readiness | existing readiness and private commercial-evidence patterns | Keep technical readiness separate from observed human evidence | Add transaction pilot and gateway/SDK offer definitions | No fabricated customers, revenue, incidents, or production results | Commercial evidence remains private and explicitly observed | readiness tests |

## Ownership rules

The frozen Transaction Plan and append-only Transaction Journal are the transaction source of
truth. Durable backends schedule work but do not redefine transaction semantics. Participant
adapters expose capabilities and effects but cannot grant authority. Existing Action Permits
authorize protected effects, existing signing providers sign evidence, existing replay ledgers
prevent token reuse, and existing Signals/Incident systems consume transaction projections.

## Compatibility and trust rules

1. Existing commands, permits, receipts, Passports, runtime sessions, and artifacts remain valid.
2. New transaction claims are optional until a transaction policy requires them.
3. Participant capability declarations are untrusted until fixture or observed conformance passes.
4. External mutation is disabled by default. Automated tests use fixtures or emulators only.
5. An approved plan is immutable. Any semantic change creates a new version and invalidates its
   approval and transaction-bound permits.
6. A possibly completed non-idempotent effect is reconciled before any retry.
7. An irreversible effect is never automatically compensated.
8. An exception, partial commit, or unknown participant outcome never becomes success.
9. Deterministic replay consumes stored decisions and never calls an LLM.
10. CodeTrials reports only the strongest guarantee proven by observed participant primitives; it
    never claims universal exactly-once behavior, universal rollback, or global ACID.

## Source-free data flow

`authorized intent → deterministic frozen plan → capability checks → preconditions →
reservations/leases → approval and transaction-bound permits → prepare/commit → journal →
reconciliation or compensation → signed outcome receipt`.

Public artifacts contain anonymous identifiers, categories, hashes, states, reason codes,
freshness/duration/retry buckets, and explicit fixture/sandbox/emulated/observed labels. Raw prompts,
tool bodies, source, diffs, logs, paths, repositories, people, customers, private URLs, hostnames,
tokens, keys, payment details, and exact financial values remain outside public transaction
artifacts.
