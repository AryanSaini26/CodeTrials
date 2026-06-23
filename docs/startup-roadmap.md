# Startup roadmap

CodeTrials is the open-source, local-first engine. AgentScope is the product
layer built on top of it. This roadmap sketches the path from local tool to
team product without getting ahead of the wedge.

## Positioning

- **CodeTrials** — local open-source benchmark/eval/observability engine.
- **AgentScope** — observability + reliability platform for AI coding agents,
  built on CodeTrials.

## Wedge

Teams are adopting coding agents that can edit code, run commands, and open PRs.
They need a **neutral, cross-vendor** way to record what agents did, compare
reliability, flag risky behaviour, and decide which agents to trust.

## Stages

### Stage 0 — Excellent local product (now)

- Trace timelines, comparison, reliability, trust profiles
- Risk and security findings, secrets redaction
- Baseline/reference validation and hidden checks
- Worktree and Docker sandboxes, parallel execution
- Git-history task mining
- CI integration, GitHub comment, static export

### Stage 1 — Design partners

- 3–5 teams running private benchmarks on their repos
- Tighten onboarding (see [design-partners.md](design-partners.md) and
  [onboarding.md](onboarding.md))
- Collect reliability data and failure patterns

### Stage 2 — Team workflow

- Shared, queryable history across runs and branches
- PR-native reporting and CI gates that block on risk
- Trend dashboards (reliability over time, regressions)

### Stage 3 — Hosted (only when demanded)

- Optional hosted history and dashboards
- Org-level trust profiles across many repos
- Cloud runners for large matrices

## Explicit non-goals (for now)

- No hosted SaaS, auth, billing, RBAC, or cloud runners yet
- No rewrite of the local engine
- No vendor lock-in; remain cross-agent and local-first

## North-star proof

> AgentScope ran 30 real repo tasks across 3–4 coding agents, with 3 attempts
> each, captured full trace timelines, measured pass rate, variance, cost,
> duration, and risk, detected dangerous file/test/dependency changes, generated
> trust profiles by task type, and published a static reliability report showing
> which AI coding agents were safe to trust.
