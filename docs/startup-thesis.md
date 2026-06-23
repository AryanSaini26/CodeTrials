# Startup thesis

## The shift

AI coding agents are moving from autocomplete to autonomous actors that edit
files, run commands, run tests, and open PRs. Teams are adopting several at once
— Codex, Claude Code, Cursor, Copilot, Devin, OpenHands, and internal agents.

## The problem

There is no neutral, repo-specific way to answer the operational questions:

- Which agent is safest and most reliable **on our codebase**?
- Which agent is best for bug fixes vs refactors vs sensitive code?
- Which agents weaken tests, edit CI, change dependencies, or leak secrets?
- Which pass public tests but fail hidden validation?
- Which is cheapest per accepted patch, with the lowest failure variance?

Vendor success messages and public benchmarks don't answer these.

## Why public benchmarks are insufficient

- They measure generic tasks, not your code, conventions, or risk surface.
- They are gameable and quickly contaminated.
- They say nothing about reliability variance, cost, or unsafe behaviour on a
  specific repository.

## Why private repo evaluations matter

Reliability and safety are properties of *agent × codebase × task type*. The only
credible signal is running agents on your real tasks, repeatedly, with hidden
checks and risk analysis — exactly what CodeTrials does, locally.

## Why this is monetizable

- Risk/security findings (test weakening, CI/dependency edits, secrets) map to
  real review and incident cost.
- A pass/block CI gate is a workflow people pay to keep their main branch safe.
- Trust profiles change procurement decisions between agent vendors.

## Distribution

- Open-source, local-first engine builds trust and adoption.
- GitHub Action + PR comments insert into existing workflows.
- Security packs and task mining lower time-to-value to minutes.

## The wedge

> CodeTrials is the CI trust layer for AI software engineers.

Start where the pain is sharpest — reliability and safety of agents on real
repos — then expand to shared team history and trend gating. See
[roadmap.md](roadmap.md) and [pricing.md](pricing.md).
