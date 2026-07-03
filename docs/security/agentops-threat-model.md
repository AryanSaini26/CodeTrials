# AgentOps Threat Model

AgentOps is local-first and fixture-friendly. This threat model covers the AgentOps control layer
specifically; the underlying systems (Runtime, Kernel, Context Firewall, Release Assurance,
Incident Forensics) carry their own threat models.

## Assets

- Public-safe artifacts (tasks, benchmarks, trust model, routing policy/decision, prefix features,
  monitor result, intervention, proof, report).
- The signing key (`CODETRIALS_AGENTOPS_KEY`).
- Local-only private detail referenced by opaque `raw_private_ref` hashes.

## Trust boundaries

- **Local machine** — full data. Private detail never leaves it.
- **Public artifacts** — categories, buckets, decisions, reason codes, hashes, signatures only.
- **API** — optional bearer-token auth and an in-memory rate limit; responses are the same
  public-safe artifacts.

## Threats and mitigations

| Threat | Mitigation |
| --- | --- |
| Leaking source/diffs/prompts/paths in artifacts | Forbidden-key checks and public-safe projections; every module has a privacy test. |
| Tampering with a decision after the fact | HMAC-SHA256 proof binds all artifacts; verification recomputes the signature. |
| Overclaiming an agent is "best" | Trust is local, evidence-bounded, and confidence-calibrated; it is not a global ranking. |
| Auto-running or auto-rolling back without consent | Switching, intervention application, and rollback are confirm-gated. |
| Fabricated production metrics | Metrics come from local records only; estimates and demo data are labeled. |
| Contributing raw data to the Intelligence Network | Only aggregate bucket tallies are contributed; an aggregate-only check enforces it. |
| Poisoned trace fixtures | Ingestion drops raw content and keeps only bucketed signals; monitor rules are deterministic. |

## Non-goals

AgentOps does not build a coding agent, an observability backend, or a hosted SaaS. It does not
auto-merge PRs or claim production access when using fixtures.
