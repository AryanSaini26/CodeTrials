# Agent FinOps policy

The FinOps policy declares budget **limit buckets** and actions for the monthly total, per agent,
and per task category. It never records billed amounts of record in public artifacts — the CLI maps
a raw monthly limit to a `low | medium | high` bucket and stores only the bucket.

## Policy shape

```yaml
version: "1.0"
budgets:
  monthly_total:
    limit_bucket: medium
    action: require_budget_approval
  per_agent:
    claude-code: { limit_bucket: medium, action: warn }
    codex:       { limit_bucket: high,   action: require_budget_approval }
  per_task_category:
    docs:        { limit_bucket: low,    action: warn }
    auth_change: { limit_bucket: low,    action: require_human_review }
```

Actions: `warn | require_budget_approval | require_human_review | restrict_agent`.

## Evaluation

`codetrials rollout finops evaluate` compares observed cost buckets (from the cost analysis) against
the policy and emits findings plus the `BUDGET_THRESHOLD_EXCEEDED` reason code when a bucket exceeds
its limit. Budget checks are also available via `codetrials rollout budget set/check`.

See [agent cost buckets](agent-cost-buckets.md).
