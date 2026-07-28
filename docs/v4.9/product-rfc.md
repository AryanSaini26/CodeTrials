# CodeTrials v4.9 product RFC

## Decision

CodeTrials will provide a security-focused transaction integrity layer for autonomous agents that
perform approved multi-step operations across independently managed systems. The layer freezes an
authorized plan, applies participant-specific safety primitives, records durable evidence, and
finishes in an explicit committed, compensated, uncertain, or manual-recovery state.

CodeTrials will not become a generic workflow engine. Temporal, Restate, DBOS, and similar systems
may schedule and recover work through adapters; CodeTrials owns transaction authorization,
invariants, compensation, reconciliation, and verifiable outcome evidence.

## Vocabulary

- **Transaction**: a bounded set of authorized effects governed by one frozen plan and one durable
  journal.
- **Intent**: the sponsor's typed goal, allowed/prohibited outcomes, resources, authority, budgets,
  deadline, approval requirements, privacy profile, and limitations.
- **Plan**: a deterministic, versioned, partially ordered graph of steps, participants, effects,
  preconditions, reservations, permits, retry rules, compensation, invariants, branches, approvals,
  and expected final state.
- **Participant**: an independently managed system or adapter that declares and demonstrates
  transaction capabilities.
- **Effect**: an externally observable state change attempted by a plan step.
- **Resource**: the anonymous, versionable subject of an effect.
- **Precondition**: a captured assertion that must remain true before an effect.
- **Reservation**: a time-bounded claim on capacity or a resource before commit.
- **Lease**: an expiring right to coordinate a reservation or step.
- **Fencing token**: a monotonically increasing value that rejects a stale coordinator.
- **Prepare**: a participant validation/staging operation that creates no unapproved final effect.
- **Commit**: the authorized request to make a prepared or directly safe effect durable.
- **Abort**: the release of uncommitted prepared state.
- **Compensation**: a separate, authorized effect that mitigates or reverses an earlier committed
  effect when its contract permits.
- **Reconciliation**: evidence gathering that determines whether a possibly completed effect
  occurred before retry, compensation, or escalation.
- **Invariant**: a deterministic safety property evaluated throughout execution.
- **Receipt**: signed, source-free evidence binding an action or final outcome to its approved plan.
- **Recovery operator**: a human with scoped authority to resolve an uncertain, irreversible, or
  partially compensated transaction.

## Guarantee model

Guarantees apply per effect, never automatically to a whole cross-system transaction.

| Guarantee | CodeTrials may report it only when |
| --- | --- |
| `exactly_once_effect` | The participant proves one atomic transaction, conditional write/CAS, transactional inbox/outbox, or equivalent primitive that both prevents duplicates and confirms one durable effect for the bound fingerprint. |
| `effectively_once` | A stable idempotency key or deterministic operation ID plus durable deduplication and a verified original result makes retries observationally equivalent to one effect. |
| `at_least_once` | Delivery may repeat, the participant accepts retries, and duplicate effects are possible or not independently excluded. |
| `at_most_once` | CodeTrials performs no automatic retry after an attempt, so loss is possible but duplicate delivery by CodeTrials is excluded. |
| `compensable` | A tested compensation contract exists, required evidence and preconditions are available, and residual state is explicitly described. |
| `best_effort` | The participant exposes no stronger proven primitive; execution and recovery limitations are recorded. |
| `outcome_uncertain` | A request may have crossed the effect boundary and neither response nor reconciliation evidence proves the resulting state. |
| `unsupported` | The requested guarantee is stronger than the participant's observed primitives or violates policy. |

`reservable`, `prepare_commit`, `reversible`, and `irreversible` describe effect capabilities, not
global delivery guarantees. CodeTrials never reports global ACID, universal exactly-once, or
universal rollback.

## Plan immutability

Approval binds the canonical plan hash. A change to a step, participant, arguments hash, authority,
resource, precondition, compensation, invariant, execution order, branch condition, or approval
requirement creates a new plan version. The prior approval and transaction-bound permits become
invalid. Dynamic execution is limited to approved bounded branches, retry rules, participant
alternatives, compensation choices, and human decision points.

## State outcomes

A transaction may finish `committed`, `committed_with_warnings`, `aborted`, `compensated`,
`compensation_partial`, `outcome_uncertain`, `manual_recovery_required`, `expired`, or
`superseded`. It must never silently report success after partial or unverified execution.

## North-star software-release scenario

1. An agent proposes a software-release transaction under existing Passport and authority evidence.
2. CodeTrials compiles, signs, and freezes an approved plan.
3. It captures commit-SHA and policy-state preconditions.
4. It reserves a fixture deployment slot with a lease and fencing token.
5. A CI fixture participant prepares its check.
6. A human approves the irreversible boundary for the exact plan hash and step set.
7. The GitHub fixture participant commits one effect and returns a signed step receipt.
8. The deployment fixture times out after a possible effect.
9. CodeTrials records `outcome_unknown` and does not retry blindly.
10. A participant probe reconciles the actual deployment state.
11. A later fixture step fails.
12. The coordinator executes approved dependency-aware compensations for compensable effects.
13. The already committed irreversible effect is placed in `manual_recovery_required`; no automatic
    rollback is claimed.
14. A signed Transaction Outcome Receipt binds the frozen plan, journal, participant outcomes,
    reconciliation, compensation, unresolved residual state, and limitations.

All participants in automated tests and demos are fixtures, sandbox adapters, or emulators. The
scenario performs no real merge, deployment, payment, customer mutation, or production action.

## Security and privacy decisions

- External mutation is disabled by default and live integrations require explicit configuration,
  a frozen approved plan, valid transaction-bound permits, and confirmation.
- Managed paths use containment checks, atomic writes, and symlink rejection.
- Public artifacts are source-free. They contain anonymous IDs, categories, hashes, states, reason
  codes, buckets, and an explicit evidence-origin label.
- Journals and receipts do not contain raw prompts, completions, tool or HTTP bodies, database
  values, messages, source, diffs, logs, paths, repositories, customer/person identifiers, URLs,
  hostnames, credentials, payment details, or exact financial values.
- Exceptions and uncertain participant results fail closed.

## Deferred

The release does not build a distributed database, consensus or locking service, scheduler cluster,
universal two-phase commit, broker, visual workflow builder, billing or payment processor,
automatic refund or production deployment, Kubernetes operator, or hosted multi-tenant service.
