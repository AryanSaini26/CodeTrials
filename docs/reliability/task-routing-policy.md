# Task Routing Policy

The routing policy is a reusable, repo-specific YAML compiled from the trust model. It maps each
task category to a preferred/fallback agent and guardrails, or to a decision.

## Example

```yaml
version: "1.0"
task_routing:
  docs:
    preferred_agent: claude-code
    fallback_agent: codex
    max_attempts: 2
    guardrails:
      - standard
  bugfix:
    preferred_agent: cursor
    fallback_agent: codex
    max_attempts: 2
    guardrails:
      - pr_firewall
  auth_change:
    decision: human_required
    guardrails:
      - appsec_validation_required
      - release_assurance_required
      - codeowners_approval
  ci_change:
    preferred_agent: codex
    fallback_agent: codex
    guardrails:
      - pr_firewall
      - release_assurance_required
  unknown:
    decision: shadow_only
    guardrails:
      - pr_firewall
```

## Rules

- Auth, payment, and infra changes route to a human with strict guardrails.
- CI, database, and security-fix changes route to the best agent under strict guardrails.
- Categories with only insufficient-evidence profiles route to shadow-only.
- Unknown work routes to shadow-only with PR Firewall.

## Validation

`routing-policy validate` checks the version, that every category has a decision or a preferred
agent, and that every entry lists guardrails.
