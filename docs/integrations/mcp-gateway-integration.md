# MCP gateway integration (v2.3)

`codetrials integrations mcp discover` discovers MCP servers/tools from a fixture into a
public-safe inventory, reusing the Gateway tool/server registry and the metadata-risk scanner.

## Flags and risk

Each tool is flagged for `unsigned`, `unauthenticated`, `unknown_provenance`, and
`tool_poisoning_risk`, and assigned a risk bucket. Unsigned/unauthenticated tools are
surfaced for review.

## Commands

```bash
codetrials integrations mcp discover --from-fixture fixtures/enterprise/mcp/servers.json --out mcp.json
codetrials integrations mcp proxy-config --out mcp-proxy-config.json
codetrials integrations mcp policy-template --out mcp-policy.yaml
codetrials integrations mcp evaluate-call --from-fixture <call.json> --out decision.json
```

## Call evaluation

`mcp evaluate-call` normalizes an MCP-style call into the Gateway call model and evaluates it
with `evaluate_call`: safe calls are allowed, secret-to-network calls are blocked, and
unattested tools require approval or block. The proxy config is **fixture-only** with network
egress blocked by default.
