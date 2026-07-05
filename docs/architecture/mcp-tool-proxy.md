# MCP / tool proxy (fixture mode)

The proxy (`proxy`) is a **fixture-first** MCP/tool proxy: it normalizes an MCP-style call, applies
DLP labels, the policy engine, and data-flow rules, and emits a gateway decision — with **no real
network required**. A real (non-fixture) proxy mode is intentionally not implemented and would be
confirm-gated.

- `proxy start --mode fixture` starts the fixture proxy; non-fixture modes refuse without `--confirm`
  and are unsupported in v2.2.
- `proxy evaluate --call <fixture>` evaluates an MCP-style call and returns a public-safe decision.
- `proxy stop --confirm` is confirm-gated.

This lets teams dry-run MCP tool governance locally before any real proxy is introduced.
