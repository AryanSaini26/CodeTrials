# Design partners

AgentScope (built on the open-source CodeTrials engine) is an observability and
reliability layer for AI coding agents. This doc is the playbook for working
with early design partners.

## Target users

Engineering teams adopting coding agents (Codex, Claude Code, Cursor, Copilot,
Devin, OpenHands, or internal agents) who need to answer:

> "What did our agents do, where did they fail, what did they cost, which ones
> are risky, and which agents should we trust on this codebase?"

Best-fit partners:

- 20–500 engineers, multiple agents in use or under evaluation
- Care about reliability, security, or spend on agents
- Have a repo with a real test suite
- A champion in platform/DevEx, security, or eng leadership

## Outreach message

```text
Hi [Name], I'm building AgentScope, an observability and reliability layer for AI coding agents.

It runs Codex, Claude Code, Cursor, OpenHands, and internal agents on your repo tasks, records what they did, compares pass rate/cost/risk, and shows which agents are safe to trust for different classes of work.

I'm looking for 3-5 design partners using AI coding tools heavily. I can help run a private benchmark on your repo and give you a reliability report showing which agent performs best.

Would you be open to a 15-minute call?
```

## Onboarding steps

1. **Intro call (15 min).** Understand which agents they use and their biggest
   pain (reliability, risk, or cost).
2. **Pick a repo and 5–15 tasks.** Curate tasks, or mine candidates with
   `codetrials generate-suite --from-git` and review them together.
3. **Wire up agents.** Start from `codetrials agent preset all`; adapt commands
   per [real-agents.md](real-agents.md). Confirm env vars and sandbox mode.
4. **Dry run** with the fake agents to validate the suite and verification.
5. **Private benchmark.** Run real agents, 2–3 attempts each, with `--trace`.
   Use `--sandbox docker` for untrusted agents.
6. **Reliability report.** Generate `codetrials github-comment latest` and a
   static site with `codetrials export latest --static-site ./site`.
7. **Readout call.** Walk through leaderboard, reliability, trust profiles, and
   notable risk findings.

## What data to collect

- Tasks used (and how they were sourced)
- Agents and versions, with env/sandbox configuration
- Pass rate, hidden pass rate, score, variance, flakiness
- Duration and estimated cost
- Risk findings (scope, test weakening, dependency/CI, secrets, dangerous cmds)
- Qualitative notes on failures

## How to run a private benchmark

```bash
codetrials run partner-suite.yaml --attempts 3 --trace --sandbox docker
codetrials compare latest
codetrials trust latest
codetrials github-comment latest --out reliability-report.md
codetrials export latest --static-site ./partner-report-site
```

Everything stays local under `.codetrials/`. No data leaves the partner's
machine; there is no hosted service, auth, or telemetry.

## How to produce a reliability report

The static export and GitHub comment together give a shareable artifact:

- **Leaderboard**: pass rate, score, risk, duration, cost, verdict
- **Reliability**: variance, flakiness, confidence by attempt
- **Trust profiles**: recommended agent per task tag
- **Per-run timelines and diffs** for deep dives

## Questions to ask after the demo

- Which result surprised you most?
- Would this change which agent you reach for, or how you review agent PRs?
- What task types do you most want covered next?
- What would make this a must-have in CI?
- Who else on your team needs to see this?
- What is the smallest version you would pay for?
