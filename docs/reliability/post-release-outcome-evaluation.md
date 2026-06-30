# Post-release Outcome Evaluation

The outcome evaluator decides whether a release outcome is `release_outcome_healthy`,
`release_outcome_degraded`, `release_outcome_unsafe`, or `release_outcome_unknown` from the
post-release telemetry summary.

## Inputs

The telemetry summary (signal categories with baseline/current buckets and a trend), plus the
gate result and monitor pack rollback triggers where present.

## Rules

- No telemetry → `release_outcome_unknown` (confidence `low`).
- `security_validation_regression` at medium+ → `release_outcome_unsafe`,
  `POST_RELEASE_SECURITY_REGRESSION`, rollback **required**.
- `error_rate` or `payment_failure_rate` at critical → `release_outcome_unsafe`,
  `POST_RELEASE_ERROR_SPIKE`, rollback **required**.
- Other regressions at high+ → `release_outcome_degraded`, rollback **recommended**.
- Minor regressions → `release_outcome_degraded`.
- No regressions → `release_outcome_healthy`.

## Output (`outcome_id` = `ctout_…`)

```
decision, reason_codes, rollback_recommended, rollback_required, confidence, created_at
```

Confidence is `high` with three or more signals, otherwise `medium` (or `low` when telemetry is
absent). The outcome is public-safe: decision, reason codes, and booleans only.

```bash
codetrials release-assurance telemetry replay --fixture <telemetry>.json
codetrials release-assurance outcome latest
codetrials release-assurance outcome-explain latest
```
