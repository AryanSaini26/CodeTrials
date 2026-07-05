# Gateway threat model

AI coding agents increasingly call tools: MCP servers, GitHub, Git, CI/CD, package managers, cloud
APIs, databases, secrets managers, Slack/Jira/Linear, deployment systems, terminals, and release/
incident tools. The security question is no longer only "did the generated code look safe?" but
"what did the agent access while doing the work?" The Gateway is the runtime control point.

## Assets

- Repository secrets, CI, dependencies, auth, payment, infra, and production systems.
- Tool credentials and the boundary between agents and tools.
- The human review boundary for sensitive operations.

## Threats and mitigations

| Threat | Mitigation |
| --- | --- |
| Unknown/compromised agent | agent identity + status; unknown/suspended/killed block |
| Unattested / signature-invalid tool | capability attestation + signature check |
| Over-broad permissions | permission inference; sensitive permissions require approval |
| Secret access | `secret_read` blocks or requires approval |
| Secret/credential exfiltration to a network tool | data-flow rule → `gateway_dataflow_blocked` |
| Customer data to a public tool | data-flow rule → block |
| Production action without review | require approval |
| Credential misuse beyond scope | credential-scope enforcement → revoke |
| MCP tool poisoning / lookalike tools | metadata risk scanner → quarantine |
| Runaway/compromised session | confirm-gated kill switch |
| Tampered evidence/proof | HMAC evidence bundle + gateway proof |

## Trust boundaries

Nothing is auto-granted or auto-run. Quarantine and kill are confirm-gated. Secret values are never
generated or stored. Decisions are scoped to a task context and policy.
