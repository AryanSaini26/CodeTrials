# 2026 Agent Reliability Benchmark — Results

> **Template.** Fill this in after running the benchmark. Generate the leaderboard
> table with `codetrials github-comment latest --out -` and paste it here, and
> drop screenshots into `screenshots/`.

## Summary

_One-paragraph headline: how many tasks, how many agents, how many attempts, and
the single most important finding._

## Leaderboard

| Agent | Pass Rate | Hidden Pass Rate | Avg Score | Risk | Avg Duration | Est. Cost | Verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| codex | — | — | — | — | — | — | — |
| claude | — | — | — | — | — | — | — |
| openhands | — | — | — | — | — | — | — |

## Reliability

_Flaky tasks, score variance, and confidence levels per agent/task._

## Risk findings

_Counts of scope violations, test weakening, dependency/CI edits, secrets, and
dangerous commands, with notable examples._

## Trust profiles by task type

_Which agent to trust for bugfix vs refactor vs auth/payment/infra work._

## Example failures

_2–3 concrete walkthroughs of where an agent failed, linking to trace timelines._

## Limitations

_See [methodology.md](methodology.md). Restate the point-in-time and
verification-quality caveats here._

## Reproduce

```bash
codetrials run benchmarks/2026-agent-reliability/tasks.yaml --attempts 3 --trace
codetrials export latest --static-site benchmarks/2026-agent-reliability/results/site
```
