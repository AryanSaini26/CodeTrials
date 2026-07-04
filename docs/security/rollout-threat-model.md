# Rollout Intelligence threat model

Rollout Intelligence is local-first and aggregate-only. This threat model covers the rollout layer;
the underlying systems (AgentOps, Release Assurance, Incident Forensics) carry their own.

## Assets

- Public-safe rollout artifacts (evidence, census, adoption, retention, cost, value, review burden,
  risk, policy compliance, governance gaps, portfolio, simulation, recommendations, delegation,
  policy-update plan).
- The signing key (`CODETRIALS_AGENTOPS_KEY`, shared with the AgentOps proof).
- Local-only budget configuration.

## Trust boundaries

- **Local machine** — full evidence. Raw amounts and identifiers never leave it.
- **Public artifacts** — team/repo buckets, agent/task categories, decision/risk/cost/value buckets,
  reason codes, hashes, signatures only.
- **API** — optional bearer-token auth and an in-memory rate limit; responses are the same
  public-safe artifacts.

## Threats and mitigations

| Threat | Mitigation |
| --- | --- |
| Leaking source/diffs/prompts/paths/names in artifacts | Bucketed evidence rows; `find_forbidden_keys` and per-module privacy tests. |
| Ranking or surveilling individual engineers | Aggregate-only design; team/repo buckets; no individual metric is computed. |
| Tampering with a recommendation after the fact | HMAC-SHA256 rollout proof binds all artifacts; verification recomputes the signature. |
| Overclaiming productivity/ROI or "best globally" | Value metrics are labeled proxies; recommendations are local and evidence-bounded. |
| Fabricated production/customer metrics | Analyses use local records/fixtures only; estimates and demo data are labeled. |
| Contributing raw data to the Intelligence Network | Only aggregate bucket tallies are contributed; an aggregate-only check enforces it. |
| Applying policy changes without consent | Policy-update apply is confirm-gated; the plan is a dry-run by default. |

## Non-goals

Rollout Intelligence does not build a coding agent, an analytics/observability platform, a
productivity-surveillance product, or hosted SaaS/billing. It never auto-runs agents, auto-merges
PRs, or auto-rolls back production.
