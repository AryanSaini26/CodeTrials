# AgentOps Rollout Intelligence

Rollout Intelligence is an org-level layer **above** AgentOps. It answers: *are AI coding agents
actually helping our organization, where are they risky, which agents are worth paying for, which
teams should get access, and what controls should we enforce?*

## Position in the stack

```text
AgentOps records + PR/release/incident history
  -> collected evidence (bucketed rows)
  -> agent census
  -> adoption + retention
  -> cost + FinOps + value proxies + review burden
  -> risk + policy compliance + governance gaps
  -> portfolio recommendation + rollout simulator
  -> rollout recommendations + delegation matrix + policy-update plan
  -> executive report + signed rollout proof
```

It reuses — and never rebuilds — AgentOps (trust, routing, monitors, proofs), Release Assurance,
Incident Forensics, the Intelligence Network, the dashboard, the API, and the SDKs. See the
[integration map](../engineering/v1.9-agentops-rollout-intelligence-integration-map.md).

## Principles

- **Local-first and aggregate-only.** Every artifact is buckets, categories, decisions, reason
  codes, hashes, and signatures. No individual engineer is ranked.
- **Honest about limits.** No exact productivity or ROI claims; no "best globally" claims;
  low-evidence pairs report `needs_more_evidence`.
- **Evidence-backed.** Every recommendation carries reason codes and evidence hashes and can be
  bound into a verifiable rollout proof.

## Modules

`evidence`, `scope`, `census`, `adoption`, `retention`, `cost`, `finops`, `value`, `review_burden`,
`risk`, `policy_compliance`, `governance`, `portfolio`, `simulator`, `recommend`, `delegation`,
`policy_update`, `proof`, `pipeline`, `report`, `github_artifacts`, `intelligence_link`, `api`,
`benchmark_suite`, `demo_fixture`, `demo_pack`, `pilot`.
