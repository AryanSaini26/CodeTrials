# Regression lab

Drift analysis tells you whether aggregate metrics moved between runs. The
regression lab is granular: for every **agent × task** pair it reports the
transition between two suite runs, so you can see exactly what started failing.

```bash
codetrials regression <baseline_run_id>              # compare against latest
codetrials regression <baseline_run_id> <candidate_run_id>
codetrials regression <baseline_run_id> --fail-on-regression   # CI gate
```

## Transitions

A pair "passes" when a majority of its attempts passed. Comparing baseline →
candidate yields one of:

- **regression** — was passing, now failing.
- **fix** — was failing, now passing.
- **stable-pass** / **stable-fail** — unchanged.
- **new** — present only in the candidate.
- **removed** — present only in the baseline.

The report lists every changed case with its pass rates and score delta.

## Gating releases

`--fail-on-regression` exits non-zero if *any* pair regressed, so you can wire it
into CI: run the benchmark on the new agent/model, compare to the last known-good
run, and block the release on a regression.
