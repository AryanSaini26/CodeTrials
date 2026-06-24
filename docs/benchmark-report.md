# Benchmark report generator

Turn a suite run into a single publishable report that combines the leaderboard,
trust dimensions, reliability, and cost/ROI.

```bash
codetrials benchmark report latest                 # Markdown to stdout
codetrials benchmark report <suite_run_id> --out report.md
codetrials benchmark data latest --out report.json # machine-readable JSON
```

## What it includes

- Suite metadata: status, run count, average score, recommended agent, flaky
  pair count, and total cost.
- A **leaderboard** ranking each agent with pass rate, mean score, aggregated
  **trust score**, **cost per pass**, and verdict.

`benchmark report` emits Markdown ready to drop into a PR, wiki, or release note.
`benchmark data` emits the same content as JSON for dashboards or further
processing. Both are advisory — review before publishing.
