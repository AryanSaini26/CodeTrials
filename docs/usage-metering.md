# Usage metering

CodeTrials records the usage metrics future pricing depends on — locally, with no
source code, diffs, logs, prompts, or secrets.

```bash
codetrials usage latest          # recent usage events
codetrials usage month           # this month's totals by event type
codetrials usage month --json usage.json
```

## Events

`report_uploaded`, `agent_run_recorded`, `github_pr_evaluated`,
`policy_check_run`, `security_scan_run`, `evidence_bundle_exported`,
`cloud_report_viewed`, `runner_minutes_used`, `artifact_storage_bytes`.

Each event stores only an event type, a quantity, an optional org/project, and a
timestamp. Metadata is checked against a forbidden-key list — anything that looks
like code, a diff, a path, or a secret is rejected.

## Pricing-relevant metrics

The monthly summary feeds the metrics pricing tiers map to: reports uploaded,
agent runs, PRs evaluated, security scans, runner minutes, artifact storage,
active projects, and active users. Metering failures never break a normal
CodeTrials command.
