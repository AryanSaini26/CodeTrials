# Memory repair and forgetting

Impact analysis follows only declared memory and artifact dependencies across derived memories,
Context Packs, frozen Transaction Plans, Operational Envelopes, Action Permits, decisions, and
executions. Recursive quarantine includes every reached descendant and invalidates affected plan
and permit hashes. This is conservative but cannot discover undeclared dependencies.

Memory Repair Plan v1 supports quarantine, correction, supersession, authority/influence reduction,
index removal, summary rebuild, Context Pack reissue, plan reverification, and human review.
Selective rollback reports affected-memory recall and unrelated-memory preservation. Counterfactual
replay compares recorded before/after context and decisions; it does not establish causal effect.

Forgetting addresses the primary backend, derived/vector/graph indexes, caches, Context Packages,
and pending replication queues. Each target must verify absence. Legal holds remain explicit and a
partial or policy-retained result is never presented as deletion. Signed Repair and Deletion Records
contain only source-free IDs, hashes, categories, statuses, and precision metrics—never deleted
content.
