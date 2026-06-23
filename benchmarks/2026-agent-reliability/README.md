# 2026 Agent Reliability Benchmark

A neutral, cross-vendor benchmark of AI coding agents run on real repository
tasks with CodeTrials / AgentScope. It measures not just "did it pass?" but
reliability across attempts, cost, duration, and risky behaviour.

## What this measures

- **Pass rate** on public verification checks
- **Hidden pass rate** where hidden checks are configured
- **Reliability**: variance and flakiness across multiple attempts
- **Risk**: scope violations, test weakening, dependency/CI edits, secrets
- **Cost and duration** per task and per passing run
- **Trust profiles** by task tag (bugfix, refactor, auth, …)

## Scope (target)

- 20–50 tasks
- 3–4 agents
- 2–3 attempts per task
- public and hidden verification where possible

## Agents

| Agent | Status | Notes |
|---|---|---|
| fake-good | runnable | deterministic baseline, always reasonable |
| fake-risky | runnable | deterministic baseline, triggers risk findings |
| codex | template | needs `CODEX_API_KEY` and the Codex CLI |
| claude | template | needs `ANTHROPIC_API_KEY` and Claude Code |
| openhands | template | needs OpenHands and `LLM_*` env vars |

## Run it

```bash
# Fake agents (no API keys required):
codetrials run benchmarks/2026-agent-reliability/tasks.yaml \
  --agent fake-good --agent fake-risky --attempts 3 --trace

# Compare, score reliability, and build trust profiles:
codetrials compare latest
codetrials trust latest

# Publish a shareable, offline report:
codetrials export latest --static-site benchmarks/2026-agent-reliability/results/site
```

## Files

- [methodology.md](methodology.md) — how tasks are chosen, run, and scored
- [tasks.yaml](tasks.yaml) — the benchmark suite (validates with `codetrials validate`)
- [report.md](report.md) — the published results writeup (template)
- `results/` — exported static sites and JSON reports
- `screenshots/` — dashboard/report screenshots for the writeup

See the top-level [report.md](report.md) for the published results once a run is
complete.
