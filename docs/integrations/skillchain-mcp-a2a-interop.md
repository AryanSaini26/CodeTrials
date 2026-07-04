# Skillchain MCP and A2A interop

`export <pkg> --format mcp-manifest` and `--format a2a-card` generate interoperability manifests for
tool and agent ecosystems. They export **metadata and contracts only** — permission categories,
required approvals, tool risk buckets, and proof/signature references — never private content.

- **MCP manifest** (`mcp-manifest/1.0`): name, version, permission categories, per-tool category/risk/
  approval, a proof reference, and limitations.
- **A2A agent card** (`a2a-agent-card/1.0`): capabilities, permission categories, required
  guardrails, a signature reference, and limitations.

`interop validate <file>` checks the schema, that a `name` is present, and that a `limitations`
statement is included. High-risk permissions and approval requirements are represented explicitly.
