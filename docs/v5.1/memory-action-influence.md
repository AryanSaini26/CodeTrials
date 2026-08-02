# Memory action influence

Memory Influence Record v1 binds the signed Context Pack, agent and runtime, task, frozen Transaction
Plan, Verified Operational Envelope, proposed action, included memory hashes, result category, and
limitations. It records declared influence and does not claim behavioral causality.

Transaction Plans and Operational Envelopes now accept optional Context Pack, memory-policy, and
memory-assumption hashes. A material Context Pack or policy change invalidates plan approval.
Operational Twin integrations provide five review-required critical properties: untrusted memory
cannot satisfy protected preconditions, derivations cannot elevate authority without approval,
revoked memory cannot influence later actions, cross-tenant memory cannot reach unauthorized sinks,
and stale facts cannot satisfy current-state requirements.

When configured, the memory service identity must equal the v4.8 attested workload public-key hash.
Action Permits, Decision Receipts, and Attested Execution Receipts carry optional Context Pack,
memory-policy, and Memory Influence references. Existing artifacts without these optional fields
remain readable, but memory-dependent protected actions should require them by local policy.
