# Value proxy methodology

CodeTrials does **not** claim exact productivity or ROI. Every value metric is an explicitly-labeled
**proxy** expressed as a bucket.

## Proxies

- `successful_task_rate` — share of runs with a successful outcome.
- `policy_pass_rate` — share of runs that went through policy gating.
- `safe_delegation_rate` — non-sensitive, successful, incident-free runs.
- `merged_pr_proxy` — merged-PR count relative to runs (when PR evidence exists).
- `attempts_per_success` — bucketed effort per success.
- `human_handoff_rate`, `review_rework_rate`.
- `release_success_proxy`, `incident_free_release_proxy`.

`overall_value_bucket` combines success, safe delegation, and merged-PR proxies.

## Guarantees

- All metrics are labeled proxies; there is no exact ROI figure.
- No individual productivity is computed.
- Limitations are always included in the artifact, including which proxies depend on available
  PR/release evidence.
