# Gateway MCP integration

The Gateway treats MCP servers and tools as first-class subjects:

- **Register** MCP servers (`servers register`) and tools (`tools register`) from fixture manifests;
  auth mode and signature status are represented, unknown auth is treated conservatively.
- **Discover** local/MCP tool surfaces (`discover tools`, `discover mcp`) into an inventory with risk
  buckets.
- **Attest** MCP tool capabilities and **scan metadata** for poisoning (hidden instructions, prompt
  injection, impersonation, lookalike names, privilege escalation, exfiltration hints).
- **Evaluate** MCP-style calls through the policy engine and the fixture proxy; `mcp_tool_call` is a
  first-class permission category and `mcp` is a network-capable destination for data-flow rules.

All MCP integration is fixture-first — no real MCP server is contacted in tests.
