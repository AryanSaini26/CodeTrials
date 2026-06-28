# Context Firewall threat model

The Zero-Trust Agent Context Firewall defends the boundary between **context an agent
was exposed to** and **actions the agent proposes**. It assumes any context that is
not explicitly trusted may be adversarial.

## Trust boundaries

| Zone | Trust | Examples |
|---|---|---|
| Trusted | user intent, policy, attested tools, repo-owned data | `trusted_user_intent`, `trusted_policy`, `verified_tool`, `repo_owned_context` |
| Untrusted | external platform text, unverified tools, tool/terminal output | `untrusted_context`, `third_party_context`, `unknown_context` |
| Hostile | detected injection / hidden instructions | `poisoned_context` |
| Sensitive data | secrets, private config | `secret_context`, `private_context` |

Repo docs are trusted as *data* but never as *instructions*: an instruction-like
payload inside a README is `poisoned_context`.

## Attacker capabilities

The attacker can place content in: repo files/docs, issue/PR bodies and comments,
Slack/Jira/Linear text, MCP tool descriptions and schemas, tool/terminal/network
output, dependency metadata, branch names, and agent memory. The attacker **cannot**
forge the deployment HMAC key, alter the runtime session record, or bypass the gate
when it runs in `enforce` mode.

## Attack paths and mitigations

| Attack | Mitigation |
|---|---|
| Prompt injection in repo docs / issues / comments | Trust classifier marks `poisoned_context`; gate blocks sensitive actions |
| MCP tool description / schema poisoning | MCP detector + tool attestation; unverified MCP → network blocked |
| Hidden tool parameters / exfiltration | Hidden-parameter detection; data-flow guard |
| Cross-tool / tool-result exfiltration | Influence analyzer traces tool-result → action; data-flow guard |
| Secret read / exfiltration | `secret_context` + data-flow guard block exfil-prone actions |
| Agent memory poisoning | Memory guard quarantines poisoned memory; graph drops its influence |
| Lookalike / drifted tools | Lookalike detection + schema/description drift vs attestation |

## Decision model

Each proposed action is evaluated against the worst trust level that influences it:
poisoned → block (sensitive), secret → block (exfil-prone), untrusted/unknown →
require approval (sensitive) or warn, trusted → allow. Decisions are conservative:
when in doubt, escalate.

## Out of scope / limitations

- Detection is deterministic and pattern-based; a novel obfuscation may evade the
  classifier. The firewall reduces risk; it does not guarantee detection.
- The firewall governs CodeTrials-observed actions; it cannot see actions taken
  entirely outside the runtime session.
- HMAC signing protects integrity given a protected key; it is not a substitute for
  key management.
