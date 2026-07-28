# CodeTrials v5.0 product RFC

## Product decision

CodeTrials v5.0 is the predictive correctness layer for autonomous enterprise operations. Before
an approved v4.9 transaction executes, it constructs a reviewed Operational Twin, explores the
relevant finite or explicitly bounded states and schedules, and returns one honest verification
status. It either finds a concrete counterexample, establishes the declared property for the
declared finite model, establishes only that no counterexample was found within a bound, requires
guards or human approval, or reports that verification is inconclusive.

It does not prove that an LLM reasons correctly, prove omitted properties, cover unmodeled systems,
or provide universal safety.

## Vocabulary

- **Operational Twin**: a versioned, source-free, finite or explicitly bounded predictive model of
  one approved agent operation and its relevant enterprise environment.
- **Model**: the deterministic IR document containing state variables, participants, resources,
  transitions, topology, limitations, and version bindings.
- **State**: one assignment of values from every declared finite domain plus explicit unknowns.
- **Transition**: a guarded, typed relation from a source state to one or more possible successor
  states, including failures and environment interference.
- **Participant**: an anonymous system or agent category with a reviewed capability contract and
  state machine.
- **Resource**: a source-free operational object with version, ownership, capacity, permission,
  lease, deployment, transaction, or approval state.
- **Environment**: bounded external conditions such as availability, network, clock, queue,
  dependency, failure, and human-approval availability.
- **Property**: a reviewed safety, bounded-liveness, ordering, authorization, consistency,
  transaction, data-flow, confidentiality, availability, budget, or convergence assertion.
- **Assumption**: an explicit condition required by the model or property, such as fairness,
  bounded retries, maximum outage, honest receipts, or a finite participant/resource set.
- **Bound**: a declared limit on a state domain, path length, schedule, retry count, time bucket,
  resource count, participant count, or backend search.
- **Counterexample**: a concrete initial state and transition sequence that violates a reviewed
  property under the recorded assumptions and bounds.
- **Guard suggestion**: a source-free, non-applied proposal for a precondition, reservation,
  lease, fencing token, serialization edge, approval, authority restriction, retry bound,
  reconciliation, compensation, or participant exclusion.
- **Operational Envelope**: a signed verification record binding the exact plan, model,
  properties, assumptions, bounds, participant contracts, authority, policy, required runtime
  guards/approvals, expiry, limitations, and backend results.
- **Runtime conformance**: comparison of projected journal/receipt observations with approved
  modeled transitions. Conformance is runtime evidence, not pre-execution proof.

## Allowed verification claims

CodeTrials may emit only:

- `invariant_proved_for_declared_model`
- `state_space_exhausted_no_violation`
- `no_counterexample_within_bound`
- `counterexample_found`
- `conditionally_verified_with_guards`
- `human_approval_required`
- `verification_inconclusive`
- `backend_failed`
- `model_invalid`
- `property_invalid`
- `model_stale`
- `environment_outside_model`
- `unsupported`

Each result identifies its model/property versions, bounds, assumptions, backend, completeness,
limitations, and exact immutable bindings. Sampled simulation is never described as proof.

## Human review boundary

Imports, trace-derived transitions, generated formal specifications, generated properties,
refinements, counterexample interpretations, and guard suggestions are drafts. An LLM may help
draft or explain them but cannot approve a model/property, alter a verdict, suppress a
counterexample, or weaken a property. Plan patches are previews and are never applied
automatically.

## Initial product scenario

The first workflow is software release verification because it exposes concurrency, ordering,
freshness, approval, compensation, and reconciliation risks while remaining deterministic in
fixtures. Identity provisioning, security remediation, and procurement fixtures follow using the
same IR rather than workflow-specific engines.
