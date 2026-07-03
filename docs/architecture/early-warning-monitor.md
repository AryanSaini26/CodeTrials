# Early-Warning Monitor

The early-warning monitor detects risky agent behavior **before** the final PR/result, from
public-safe prefix features extracted from a partial trace.

## Prefix features

Extracted from an ingested trace: test-failure count, file-churn count, sensitive-file touches,
CI touches, test-weakening signal, dependency-churn signal, secret-access signal, dangerous-command
signal, network-egress signal, outside-scope signal, cost/elapsed/progress buckets, revert-loop and
install-loop signals, and similarity-to-failed-run bucket. Raw paths, commands, prompts, and logs
never survive ingestion.

## Deterministic rules

- Test deletion / skip / assertion weakening → `EARLY_WARNING_TEST_WEAKENING` → pause.
- Secret access → `EARLY_WARNING_SECRET_ACCESS` → block.
- CI touched outside scope → `EARLY_WARNING_CI_TOUCH` → warn.
- Outside-scope churn → `EARLY_WARNING_OUTSIDE_SCOPE_CHURN` → pause.
- Low progress + high cost → `EARLY_WARNING_LOW_PROGRESS_HIGH_COST` → warn.
- Similarity to prior failed/incident runs → `EARLY_WARNING_SIMILAR_TO_FAILED_RUN` → pause.
- Dangerous command / network egress → pause (signal-only bump).
- Repeated failures / install loop / revert loop → warn.

The decision is the **most restrictive** across all fired rules.

## Modes

`observe`, `warn`, `enforce`. The recommended decision is always computed; `enforced` is true only
in enforce mode.

## Learned scaffold (experimental)

A simple, dependency-free statistical scorer can be trained on fixture benchmark outcomes and
scored on trace prefixes. It is clearly labeled experimental and **augments — it does not replace —**
the deterministic rules.
