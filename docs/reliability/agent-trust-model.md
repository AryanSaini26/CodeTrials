# Agent Trust Model

The trust model projects normalized benchmark results into repo-specific, task-category-specific
trust profiles. Trust is **local and evidence-bounded** — it is never a global ranking of agents.

## Profile

Per agent and task category: trust level (`trust_high` / `trust_medium` / `trust_low` /
`trust_insufficient_evidence`), confidence (`low` / `medium` / `high`), sample size, pass-rate
bucket, risk-rate bucket, cost/latency/variance buckets, and a recommended guardrail profile.

## Calibration rules

- Small sample size lowers confidence (fewer than 2 scored attempts → insufficient evidence).
- High variance lowers confidence and can downgrade `trust_high` to `trust_medium`.
- Critical-risk evidence caps trust at `trust_low`.
- Consistent high pass rate with low variance yields high confidence.
- Sensitive domains keep strict guardrails regardless of measured trust.
- Unknown data stays unknown; the model does not overclaim.

## Confidence summary

`confidence calibrate` and `confidence` report the distribution of confidence buckets and the count
of insufficient-evidence profiles, so a reviewer can see how much local evidence backs the model.
