# Agent Trust Index

The CodeTrials Agent Trust Index is a recurring, independent benchmark of AI
coding agents — built to be honest, not to crown a winner.

```bash
codetrials trust-index create 2026-q3
codetrials trust-index run 2026-q3        # ingests the warehouse, snapshots aggregates
codetrials trust-index report 2026-q3
codetrials trust-index publish 2026-q3 --out site/
```

## Data dimensions

Per agent and task type: sample size, correctness, hidden, and security scores,
policy-violation / test-weakening / CI-weakening rates, cost per trusted task,
mean duration, and a 95% confidence interval.

## Anti-overclaiming

Every report carries a prominent **"NOT a universal ranking"** warning plus
sample size, task mix, confidence intervals, missing-data notes, and
limitations. Small samples widen confidence sharply, and that is shown.

## Output

`publish` writes a static site: `index.html`, `data.json` (raw aggregate JSON),
and `report.md`. It never exposes private code — only aggregates.
