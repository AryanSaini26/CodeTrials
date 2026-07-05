# GitHub Actions integration (v2.3)

`codetrials integrations ci github-actions ingest-fixture` ingests CI workflow runs and
`... evaluate` scores them for supply-chain / agent-driven risk.

## Signals

- `conclusion` (success/failure/unknown)
- trigger event and actor type (bot vs user)
- whether the run modified the CI workflow definition (a supply-chain concern)

## Decisions

- Failure → warn.
- Agent-triggered deployment → require approval.
- Agent modifying the CI workflow → require approval.
- Unknown → insufficient context.

All records are public-safe: workflow buckets, conclusions, actor types, and hashes only —
no logs, YAML, paths, names, or emails.
