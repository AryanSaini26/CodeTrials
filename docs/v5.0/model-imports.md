# Operational Twin model imports

All v5.0 importers create deterministic, source-free `review_required` drafts. No import can approve
a model or property.

- Frozen v4.9 Transaction Plans are hash checked and projected with participant/resource
  categories, dependencies, preconditions, reservations, approvals, retries, and limitations.
- OpenAPI drafts infer operation categories, conditional requests, response classes, and declared
  idempotency without retaining paths, URLs, operation names, or bodies.
- AsyncAPI drafts infer publish/subscribe categories while leaving order and delivery guarantees
  untrusted.
- MCP and A2A declarations remain untrusted and require authority/participant contract bindings.
- SQL imports accept only explicitly approved source-free schema summaries and never database
  values.
- Kubernetes imports accept only bounded fixture workload categories and never cluster identity.
- Trace imports suggest observed transition categories but cannot silently redefine an approved
  model.
