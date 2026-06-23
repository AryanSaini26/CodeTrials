# Acquisition thesis

A candid view of who might acquire a CodeTrials-shaped company and why — and what
has to be true first.

## Potential acquirer categories

- **AI coding-agent vendors** (agent makers) — want neutral reliability/safety
  evidence, and to insert evaluation into their customers' workflows.
- **Developer platforms** (GitHub/GitLab and similar) — want agent governance and
  PR-native trust gating as part of the SCM/CI surface.
- **CI companies** — want a reliability/security gate for agent-authored changes.
- **Observability companies** — want the agent-action trace and trust layer.
- **DevSecOps / code-security companies** — want behaviour-level agent risk
  findings (test weakening, CI/dependency tampering, secrets) next to SAST.

## Why each would care

CodeTrials produces a *workflow-inserted, data-rich* artifact: which agents are
safe to trust on real code, enforced in CI. That is strategic to anyone whose
product touches agents, repos, CI, or code security.

## What has to be true first

> Acquisition requires usage, data, revenue, distribution, or strategic workflow
> insertion. A clean GitHub repo alone is not enough.

Concretely, build toward:

- **Usage**: teams running CodeTrials regularly on real repos.
- **Distribution**: GitHub Action adoption and PR-comment presence.
- **Data**: a credible public benchmark plus private reliability reports.
- **Workflow insertion**: the policy gate becoming a required check.
- **Revenue**: paid private benchmarks and team CI gating.

## Honest risks

- Agent vendors may build "good enough" internal evals.
- Platforms may ship native governance.
- The moat is neutrality, cross-vendor breadth, depth of risk findings, and
  distribution — not the code itself.
