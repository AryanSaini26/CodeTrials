# Review burden analysis

Measures the downstream human review burden created by AI-agent work, by agent, task category, and
sensitive domain. Buckets only — no file paths, churn counts, or review text.

## Signals

The burden bucket combines the per-row `review_burden_bucket` (run-weighted) with pressure from
early-warning signals: outside-scope churn, patch-size growth, repeated test failures, added test
skips, test deletion, CI touch, dependency churn, and assertion weakening. Heavy signal pressure
raises the bucket by one level.

## Outputs

`overall_burden_bucket`, `burden_by_agent`, `burden_by_task_category`,
`burden_by_sensitive_domain`, and `manual_approval_required_bucket`, each `low | medium | high |
unknown`, plus limitations.

## Limitations

Review burden is a proxy. It is evidence-bounded and never exposes raw churn, paths, or review
content.
