# Skillchain threat model

Agent skills and playbooks are software dependencies. They can carry task instructions, shell
commands, scripts, tool/MCP references, repo assumptions, deployment steps, unsafe permissions,
credential-handling mistakes, and malicious or vulnerable snippets. Skillchain treats them as a
supply chain.

## Assets

- The target repository and its secrets, CI, dependencies, auth, payment, and infra.
- The private registry and its packages/signatures/provenance.
- The human review boundary for sensitive operations.

## Threats and mitigations

| Threat | Mitigation |
| --- | --- |
| Secret/credential leakage in content | `scanner` secret patterns → `package_scan_failed` |
| Dangerous shell commands (`rm -rf /`, `curl \| sh`) | `scanner` dangerous-command rules |
| Network exfiltration | `scanner` exfiltration + `network_access` permission |
| CI / test / scanner weakening | `scanner` ci-modification / test-weakening / suppression rules |
| Prompt injection / self-modifying instructions | `scanner` prompt-injection / self-modifying rules |
| Over-broad permissions | `permissions` inference → sensitive categories require approval |
| Risky MCP/tool references | `tools` analysis → sensitive tool categories require approval |
| Repo mismatch | `compatibility` → incompatible blocks sensitive installs |
| Tampered package/BOM/proof | HMAC signature + Skill-BOM + install proof verification |
| Revoked/vulnerable versions | `advisory` + `revocation` block or require approval |
| Untrusted publish/install | confirm-gated publish/install; policy engine gates |

## Trust boundaries

Trust is **scoped to a repo and a policy** — never global. Text instructions are never assumed
harmless. Nothing is auto-installed or auto-run. Sensitive operations require a human.
