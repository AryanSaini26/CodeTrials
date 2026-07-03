# Agent Trust Router

The trust router selects the best agent for a task using the repo-specific trust model and a
compiled routing policy.

## Inputs

- **Classified task** — task category, risk domain, complexity bucket, guardrail profile.
- **Routing policy** — per-category preferred/fallback agents, max attempts, and guardrails, or a
  decision (`human_required`, `shadow_only`, `blocked`).
- **Trust model** (optional) — per-agent, per-category trust level and confidence for the routing
  confidence.

## Decisions

`route_to_agent`, `route_to_fallback`, `route_to_human`, `route_shadow_only`, `route_blocked`.

- Sensitive categories (auth, payment, infra) route to a human.
- CI, database, and security-fix changes route to an agent under strict guardrails.
- Categories without enough local evidence route to shadow-only.
- A low-trust preferred agent softens `route_to_agent` to `route_to_fallback`.

## Reason codes

`AGENT_HIGH_TRUST_FOR_TASK`, `AGENT_LOW_TRUST_FOR_TASK`, `INSUFFICIENT_ROUTING_EVIDENCE`,
`HUMAN_REQUIRED_FOR_SENSITIVE_TASK`.

## Guardrail planner

The guardrail planner maps each required guardrail profile to the existing CodeTrials subsystem
that enforces it (PR Firewall, Execution Kernel, Context Firewall, AppSec validation, Release
Assurance, Incident-sensitive handling, CODEOWNERS approval). It references those systems; it does
not reimplement them.

## Output

A public-safe routing decision with the preferred/fallback agent, max attempts, required
guardrails, confidence, reason codes, and evidence hashes.
