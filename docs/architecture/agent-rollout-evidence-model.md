# Agent rollout evidence model

Collected evidence is the single input to every rollout analysis. The unit is an **evidence row**
keyed by `(agent_category, task_category, team_bucket, repo_bucket)` carrying bucketed tallies and
linkage flags — never raw source, diffs, logs, prompts, paths, names, emails, repo names, or
secrets.

## Sources

- **AgentOps store**: routing decisions, monitor results, interventions, trust profiles.
- **PR history fixture**: merged-PR proxy, review burden, cost buckets.
- **Release history fixture**: release regressions, release-linkage.
- **Incident history fixture**: incident attribution linkage.

Missing sources are recorded in `missing_sources`, never silently ignored. Confidence is derived
from row count, total runs, and how many sources are present.

## Evidence row fields (all public-safe)

`agent_category`, `task_category`, `team_bucket`, `repo_bucket`, `run_count`, `success_count`,
`failure_count`, `routing_decision_counts`, `monitor_decision_counts`, `intervention_counts`,
`risk_signal_counts`, `cost_bucket`, `review_burden_bucket`, `trust_level`, `confidence`,
`guardrail_profile`, `sensitive`, `policy_gated`, `shadow_observed`, `human_review`,
`incident_linked`, `release_regression`, `merged_pr_count`, `first_use_period`, `repeat_use`.

## Merging

Rows sharing a key are merged by summing tallies and taking the strongest signal (sensitive OR,
policy_gated AND, incident/regression OR). The bundle carries an `evidence_id`, `time_window`,
`sources`, `missing_sources`, per-source `evidence_hashes`, and a `confidence` bucket.
