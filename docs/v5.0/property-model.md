# Property and assumption model

Property Specification v1 supports safety, bounded liveness, ordering, authorization, segregation
of duties, resource consistency, transaction atomicity, compensation, idempotency, data flow,
confidentiality, integrity, availability, budget, human approval, temporal deadline, convergence,
deadlock freedom, starvation freedom, and explicitly reviewed custom properties.

Every bounded temporal property declares its bound. Properties reference explicit assumption IDs;
missing assumptions invalidate compilation. Assumptions capture reviewed categories such as fair
scheduling, network outage, retries, honest receipts, queue length, finite agent sets, bounded
resources, faults, and environment behavior.

The `safe-software-release` profile installs review-required drafts for authority conservation,
duplicate effects, irreversible approvals, fresh CI, fencing, orphan credentials, data flow,
ownership, segregation of duties, multi-agent authority, reconciliation, reservations,
compensation, and approval deadlines. `model review --confirm` and `property review --confirm`
create hash/version-bound approval records. Generated artifacts cannot approve themselves.
