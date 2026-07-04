# WorkGraph threat model

WorkGraph is local-first, confirm-gated, and aggregate-only. This threat model covers the
orchestration layer; the underlying systems (AgentOps, Rollout, Runtime, Kernel, Context Firewall,
AppSec, Release Assurance, Incident Forensics) carry their own.

## Assets

- Public-safe WorkGraph artifacts (requirement, impact, graph, simulation, routing, plans, node
  results, verification, integration, release gate, evidence, proof, playbook).
- The signing key (`CODETRIALS_AGENTOPS_KEY`, shared with the AgentOps/rollout proofs).

## Trust boundaries

- **Local machine** — full detail; raw requirement text and identifiers never leave it.
- **Public artifacts** — categories, buckets, decisions, reason codes, hashes, signatures only.
- **API** — optional bearer-token auth and an in-memory rate limit; runs are fixture-mode only.

## Threats and mitigations

| Threat | Mitigation |
| --- | --- |
| Leaking source/diffs/prompts/paths/names in artifacts | Hashed node descriptions, redacted summaries, `find_forbidden_keys`, and per-module privacy tests. |
| Auto-running agents / auto-merging / auto-deploying | `enforce` mode requires `--confirm`; integration produces a package, never a merge; no deploy. |
| Tampering with a graph or decision | HMAC-SHA256 WorkGraph proof binds all artifacts; verification recomputes the signature. |
| Running an unsafe generated graph | Compilation is deterministic; a graph is only trusted once it validates; sensitive nodes require human review. |
| Claiming end-to-end autonomy | Never claimed without evidence; human-required nodes and release gates are explicit. |
| Contributing raw data to the Intelligence Network | Only aggregate bucket tallies are contributed; an aggregate-only check enforces it. |

## Non-goals

WorkGraph does not build a coding agent, a LangGraph/CrewAI/AutoGen clone, or hosted SaaS. It does
not remove humans from sensitive work.
