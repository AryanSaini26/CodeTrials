# Public benchmark campaigns

A campaign aggregates multiple suite runs into a single public proof report —
the kind of "2026 AI Coding Agent Trust Report" you publish to build credibility.

```bash
codetrials benchmark campaign create 2026-agent-pr-trust --agents claude,codex,copilot,cursor
# run your suites, then link their results:
codetrials benchmark campaign add-result 2026-agent-pr-trust latest
codetrials benchmark campaign report 2026-agent-pr-trust --format markdown --out report.md
codetrials benchmark campaign report 2026-agent-pr-trust --format json --out data.json
```

## What it produces

The report aggregates every linked suite run into a cross-suite leaderboard
(attempts, pass rate, averaged trust score per agent), with a methodology section
and an honest **limitations** section. JSON is emitted for a static site or
charts.

## Suggested target

- 3 repos · 30–50 tasks · 3–5 agents · 3 attempts each
- public **and** hidden verification, security packs, and policy gates
- evidence bundles for auditability

## Privacy

The report contains only aggregated metrics and agent names — **no private
source code**. Pair it with [dataset export](dataset-export.md) to publish the
tasks themselves (hidden tests stay hashed).
