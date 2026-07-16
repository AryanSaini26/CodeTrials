# MCP relying-party enforcement

CodeTrials places assurance *after* MCP identity/authorization; it does not become an MCP
authorization server (`exchange/mcp_adapter.py`).

## Authorization-context normalizer (Ticket 021)

`normalize_mcp_context` accepts a **source-free summary** of an MCP authorization outcome (transport,
authz mode, subject category, issuer, audience/protected resource, scopes, enterprise-managed status,
client-credentials status, tool category, requested operation, credential freshness, authz status)
and **rejects raw material** — access/ID tokens, ID-JAGs, authorization codes, refresh tokens, client
secrets, and tool arguments are refused. Missing context normalizes to `authz_status = missing`.

## Enterprise-managed compatibility (Ticket 022)

The flow is: the enterprise IdP authorizes MCP access → the MCP authorization layer validates
identity/audience/scopes → CodeTrials receives a normalized summary → CodeTrials independently
evaluates the passport and action posture. **Both** must pass; a valid passport cannot rescue a
failed OAuth/enterprise authorization, and a valid token cannot bypass failed assurance. The most
restrictive result wins. Identity authorization stays external.

## Protected-tool policy (Ticket 023)

Tools are classified by impact: read-only metadata, read-only business data, write/mutation, external
communication, credential-related, source-control mutation, CI/deployment, sensitive-data,
administrative, unknown. **Unknown tools never default to low risk** — they map to the mutating
profile. Enterprise overrides and conservative unknown handling are supported; raw descriptors are
not stored.

## Admission middleware & bypass (Ticket 024)

`mcp_admit` maps the tool to an action profile, runs the deterministic admission evaluator, and — on
`admit` — issues an Action Permit and a Decision Receipt. `enforce_mcp_tool` runs at the protected
boundary: a missing permit is `EXCHANGE_BYPASS_DETECTED`, a mis-bound permit is a bypass attempt, and
a single-use permit cannot be consumed twice. No raw tool input/output is persisted; external
execution is never performed in tests.
