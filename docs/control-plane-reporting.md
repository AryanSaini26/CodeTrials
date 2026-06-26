# Rollout scorecard & executive reports

## Rollout scorecard

A single readiness-to-scale answer (0-100) with explainable sections, top
blockers, and recommended actions.

```bash
codetrials rollout scorecard --since 30d
```

Bands: 0-25 unsafe to scale · 26-50 limited pilots · 51-75 scale with strict
policy · 76-100 ready for broader rollout.

## Audience reports

Three reports from the same data source, exportable as HTML (default) or
Markdown (by file extension):

```bash
codetrials board report --out board-report.html
codetrials ciso report --out ciso-report.html
codetrials engineering report --out engineering-report.md
```

- **Board** — adoption, risk reduced, rollout score, next decision.
- **CISO** — policy violations, security/hidden-test rates, audit/retention
  posture (explicitly *not a certification*).
- **Engineering** — agent performance by task, hidden failures, cost/ROI.
