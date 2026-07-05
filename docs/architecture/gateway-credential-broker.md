# Gateway credential broker

The broker issues **scoped, short-lived, fixture-only** credential leases. **Secret values are never
generated, stored, or emitted** — a lease is a scope of permission categories, a TTL bucket, and a
hash of a synthetic fixture token.

- `credentials plan` derives a scope from the agent, tool, and context. Sensitive permissions in a
  sensitive context are moved to `denied_scope_categories`; the plan flags `requires_approval`.
- `credentials issue --mode fixture` mints a lease (`credential_issued`). Non-fixture modes are not
  supported.
- `credentials revoke <lease> --confirm` revokes a lease (`credential_revoked`).
- The policy engine reads the lease scope: a call outside the lease scope triggers
  `gateway_revoke_credential` (`GATEWAY_CREDENTIAL_SCOPE_EXCEEDED`).

Public lease artifacts contain only scope categories, TTL buckets, states, and hashes.
