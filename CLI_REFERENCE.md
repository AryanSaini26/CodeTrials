# CLI reference by feature and release

Prefix CLI commands with `uv run` in a source checkout. The [technical reference](PROJECT_REFERENCE.md) covers setup, release boundaries and Continuous Agent Assurance. For the Product Experience, see [frontend/](frontend/) and use `npm run` there to list available scripts.

| Component | Command help | Release check or guide |
| --- | --- | --- |
| AI Change Incident Forensics and Recovery | `codetrials incident ingest --help` | `codetrials v1.7 readiness` |
| AgentOps Control Plane | `codetrials agentops --help` | `codetrials v1.8 readiness` |
| Rollout Intelligence | `codetrials rollout --help` | `codetrials v1.9 readiness` |
| WorkGraph | `codetrials workgraph --help` | `codetrials v2.0 readiness` |
| Skillchain | `codetrials skillchain --help` | `codetrials v2.1 readiness` |
| Agent Access Gateway | `codetrials gateway --help` | `codetrials v2.2 readiness` |
| Enterprise Agent Security Gateway | `codetrials enterprise --help` | `codetrials v2.3 readiness` |
| Continuous Agent Red Team | `codetrials redteam --help` | `codetrials v2.4 readiness` |
| Agent Detection & Response | `codetrials adr --help` | `codetrials v2.5 readiness` |
| Agent Trust Center | `codetrials trust --help` | `codetrials v2.6 readiness` |
| Agent Telemetry Sensor Runtime | `codetrials sensor --help` | `codetrials v2.8 readiness` |
| Unified Console | `codetrials console --help` | `codetrials v2.9 readiness` |
| Design Partner Launch Kit | `codetrials launch demo-pack --help` | `codetrials v3.0 readiness` |
| Public Launch Surface | `codetrials market demo-pack --help` | `codetrials v3.1 readiness` |
| Agentic Change Assurance | `codetrials change --help` | `codetrials v3.3 readiness` |
| Live GitHub App + CI Pilot Bridge | `codetrials live --help` | `codetrials v3.4 readiness` |
| MCP Trust Fabric + Tool Posture Scanner | `codetrials mcp-trust --help` | [Guide](PROJECT_REFERENCE.md) |
| Agent Identity & Authorization Fabric | `codetrials identity --help` | [Guide](PROJECT_REFERENCE.md) |
| Agentic Exposure Management | `codetrials exposure --help` | [Guide](PROJECT_REFERENCE.md) |
| Continuous Agentic Exposure Management | `codetrials control-tower --help` | [Guide](PROJECT_REFERENCE.md) |
| Enterprise Evidence Router | `codetrials evidence-router --help` | [Guide](PROJECT_REFERENCE.md) |
| Paid Pilot Appliance | `codetrials assessment --help` | [Guide](PROJECT_REFERENCE.md) |
| Continuous Assurance | `codetrials contract --help` | [Guide](PROJECT_REFERENCE.md) |
| Agent Trust Exchange | `codetrials exchange --help` | [Guide](PROJECT_REFERENCE.md) |
| Commercial Proof | `codetrials commercial --help` | [Guide](PROJECT_REFERENCE.md) |

For local fixtures, MCP Trust does not perform unauthorized live MCP scanning. Read the [MCP Trust architecture](docs/architecture/mcp-trust-fabric.md), [privacy boundaries](docs/security/mcp-trust-privacy-boundaries.md) and [demo script](docs/demo/mcp-trust-demo-script.md) before using these commands.

```bash
uv run codetrials mcp-trust benchmark run all
uv run codetrials mcp-trust privacy check --target .codetrials/mcp-trust/latest
uv run codetrials mcp-trust demo pack trusted-local-github --out mcp-trust-demo/
```

## Review one selector change

1. Prepare a baseline and a candidate report with the same suite and task IDs. Use the [record format](README.md#did-switching-selectors-break-anything).
2. Run `uv run python -m codetrials.paired_review before.json after.json`. Read observed_regressions first, then inspect lost_pass for dropped coverage and incomplete_either for missing evidence.
3. Run `uv run --frozen python tools/shadow_review.py` to check transition accounting against the separate decision table. If the job reports an example, reproduce that input using its case number at the same revision. Each case checks the accounting logic, not the underlying patch.
4. Compare the results with the normal test output. Keep missing labels null when [recording a review](ADVISORY.md#live-pilot-on-codetrials).
