# v4.7 Underwriting Workspace

The managed workspace lives at `.codetrials/underwriting/`.

Managed directories:

- `config`
- `private`
- `submissions`
- `exposure`
- `incidents`
- `evidence`
- `appetite`
- `recommendations`
- `conditions`
- `records`
- `portfolios`
- `scenarios`
- `covenants`
- `renewals`
- `claims`
- `network`
- `benchmarks`
- `partners`
- `reports`
- `demo`
- `latest`

Supported configuration profiles:

- `fixture`
- `vendor-readiness`
- `broker-review`
- `mga-review`
- `insurer-review`
- `reinsurer-review`
- `portfolio-analysis`
- `consortium-preview`
- `public-sample`
- `production-disabled-by-default`

Production is disabled by default for every profile in v4.7. Private material belongs under
`private/`, which contains its own `.gitignore`.

## CLI

- `codetrials underwriting init`
- `codetrials underwriting status`
- `codetrials underwriting doctor`
- `codetrials underwriting reasons`
- `codetrials underwriting boundaries`
- `codetrials underwriting privacy-check`
- `codetrials underwriting clean --dry-run`
- `codetrials underwriting clean --confirm`
- `codetrials underwriting readiness preview`
- `codetrials underwriting demo run --scenario broker-evaluates-coding-agent`
- `codetrials v4.7 readiness`

Cleanup removes only managed `private/` and `latest/` material after explicit confirmation.
Participant deletion is confirm-gated and limited to managed artifacts whose names contain an
anonymous `participant-*` identifier.
