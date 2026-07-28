# Transaction Plan v1

The plan is a dependency graph of participant effects with preconditions, reservations, retries,
compensation, invariants, approval boundaries, and expected final state. Validation rejects cycles,
unreachable steps, unsafe irreversible ordering, resource conflicts, and unbounded retries. Freezing
canonicalizes, hashes, and signs the complete approved plan; later changes invalidate approvals.
