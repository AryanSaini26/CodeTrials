# Operational state and snapshot model

State Variable v1 binds an anonymous variable identifier to one finite or explicitly bounded IR
type, one known/unknown/uncertain value, a fixture/synthetic/modeled/observed provenance category,
and a monotonic version. Known values are domain checked. Unknown and uncertain values carry an
uncertainty category and are always non-permissive.

Resource State captures version, ownership, capacity, status, permissions, lock/lease,
deployment, transaction, and approval state. Environment State captures participant availability,
network, clock bucket, queue, dependencies, failures, and human-approval availability. Every field
uses the same explicit State Value representation.

Snapshots contain no source values or private identifiers. They bind the model, capture/expiry
times, Lamport counter, parent and observed-version hashes, typed variables, resources,
environment, and limitations. IDs and digests derive from deterministic canonical content.
Comparison reports changed variables/resources, unknown variables, and conservative causal order.
A snapshot is stale after expiry or a model/version binding mismatch.
