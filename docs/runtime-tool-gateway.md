# Runtime tool gateway

The Runtime tool gateway is a local pre-action proxy for agent tool calls. It
validates `tools.yaml`, enforces a small allow/block policy before forwarding,
records every decision as redacted JSONL, and can replay a gateway session.

```yaml
tools:
  - name: safe.echo
    protocol: http
    url: http://127.0.0.1:8769/tool

  - name: safe.rpc
    protocol: jsonrpc
    url: http://127.0.0.1:8769/rpc

policy:
  default: block
  allow:
    - safe.echo
    - safe.rpc
  block:
    - danger.delete
```

```bash
codetrials runtime gateway validate tools.yaml
codetrials runtime gateway http tools.yaml safe.echo --payload '{"message":"hi"}'
codetrials runtime gateway jsonrpc tools.yaml '{"jsonrpc":"2.0","id":1,"method":"safe.rpc","params":{}}'
codetrials runtime gateway replay gateway-session-id
```

The gateway is intentionally conservative:

- unknown tools are blocked;
- tools listed in `policy.block` are blocked even if the default is `allow`;
- `policy.default: block` requires a tool to be listed in `policy.allow`;
- request/response/error records are secret-redacted before being written under
  `.codetrials/tool-gateway/<session>.jsonl`.

This is not a sandbox. It is a deterministic routing and audit layer that lets
agent wrappers ask CodeTrials before invoking HTTP or MCP-style JSON-RPC tools.
