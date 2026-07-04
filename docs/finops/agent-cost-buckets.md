# Agent cost buckets

All cost figures in Rollout Intelligence are **bucketed estimates** derived from local evidence —
never billed spend, and never a raw currency amount in a public artifact.

## Buckets

Per-row cost is a `low | medium | high | unknown` bucket. Aggregations (by agent, team, repo, task
category) compute a run-weighted average rank and map it back to a bucket. Unknown cost is reported
honestly via `unknown_cost_bucket` and never guessed.

## Dimensions

`agent_cost_bucket`, `team_cost_bucket`, `repo_cost_bucket`, `task_category_cost_bucket`,
`attempt_cost_bucket`, `successful_task_cost_bucket`, `failed_task_cost_bucket`,
`review_cost_proxy_bucket`, `intervention_cost_bucket`, `unknown_cost_bucket`,
`overall_cost_bucket`. The analysis is always flagged `is_estimate: true`.

## Budgets

Budget limits are also buckets. A monthly limit set in currency is mapped to `low` (<500), `medium`
(<2000), or `high` and stored only as the bucket. See
[agent FinOps policy](agent-finops-policy.md).
