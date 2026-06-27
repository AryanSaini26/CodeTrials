# Agent Trust Index

The CodeTrials Agent Trust Index is a recurring, independent benchmark of AI
coding agents — built to be honest, not to crown a winner.

```bash
codetrials trust-index create 2026-q3
codetrials trust-index run 2026-q3        # ingests the warehouse, snapshots aggregates
codetrials trust-index report 2026-q3
codetrials trust-index publish 2026-q3 --out site/
```

Trust Index v2 adds a public-benchmark-ready, confidence-aware projection:

```bash
codetrials trust-index v2 build
codetrials trust-index v2 report --out site/trust-index
codetrials trust-index v2 publish --dry-run
```

## Data dimensions

Per agent and task type: sample size, correctness, hidden, and security scores,
policy-violation / test-weakening / CI-weakening rates, cost per trusted task,
mean duration, and a 95% confidence interval.

v2 also exposes rank, agent version, language, repo category, PR acceptance
proxy, hidden-test pass rate, security-finding rate, dependency-risk rate,
runtime-block rate, cost per verified task, confidence label, and row-level
limitations. If a dimension is not available from the local aggregate warehouse,
the report says `unknown` instead of guessing.

## Anti-overclaiming

Every report carries a prominent **"NOT a universal ranking"** warning plus
sample size, task mix, confidence intervals, missing-data notes, and
limitations. Small samples widen confidence sharply, and that is shown.

## Output

`publish` writes a static site: `index.html`, `data.json` (raw aggregate JSON),
and `report.md`. It never exposes private code — only aggregates.

`trust-index v2 publish --no-dry-run --out site/trust-index` writes a v2 static
site with `index.html`, `data-v2.json`, and `report.md`. The command defaults to
dry-run so public publication remains an explicit choice.
