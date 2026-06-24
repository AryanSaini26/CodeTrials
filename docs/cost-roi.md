# Cost & ROI engine

CodeTrials estimates each run's cost from the agent's `cost` config
(`fixed_per_run_usd` + `per_minute_usd`). The cost engine rolls those up across a
suite and relates spend to *passing results*.

## Summaries

```bash
codetrials cost latest                 # total + per-agent breakdown
codetrials cost latest --by-task-type  # group by task tag instead
codetrials cost latest --by-agent --by-task-type
```

Each summary shows runs, how many were priced (coverage), total cost, and mean
cost per priced run.

## Return on investment

```bash
codetrials cost latest --roi
```

ROI relates cost to outcomes per bucket:

- **Cost per pass** — total spend ÷ passing runs. A cheap agent that never passes
  has *no* cost-per-pass and is not a bargain.
- **Passes per dollar** — passing runs ÷ total spend.

The lowest cost-per-pass agent is highlighted as "best value." Treat it as an
input to a decision, not an automated verdict.

## Importing measured costs

Estimates are a starting point. Once you have real billing or token data, import
it so reports reflect actual spend:

```bash
codetrials cost import costs.json   # {"<run_id>": 0.12, ...}
codetrials cost import costs.csv    # columns: run_id, cost_usd
```

JSON also accepts a list of `{run_id, cost_usd}` objects. Imported costs replace
the stored estimate for each matching run and mark it as priced; unmatched run
IDs are reported.
