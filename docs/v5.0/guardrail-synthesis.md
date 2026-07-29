# Guardrail synthesis

The synthesis service maps reviewed counterexamples to review-required suggestions for
preconditions, reservations, leases, fencing, serialization, approvals, authority narrowing,
retry reduction, reconciliation, compensation, irreversible-step ordering, and participant
separation. Approval-boundary candidates are emitted before modeled irreversible categories.

Optional Z3 search minimizes the number of selected guards within the explicitly supplied
candidates and required guard kinds. Backend absence or an incomplete candidate set is
inconclusive. A Transaction Plan patch is always a preview: it creates a draft projection, never
mutates or freezes the source plan, invalidates prior approval, and requires both authorized
review and bounded property-preservation rechecking before any later workflow can use it.
