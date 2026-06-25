# Monthly reports & alerts

Make CodeTrials valuable every month, not just once — recurring reports and
configurable alerts that flag when agents get riskier.

```bash
codetrials monthly report --out monthly.md
codetrials alerts list
codetrials alerts configure --security-finding-rate-max 0.15 --policy-block-rate-max 0.25
```

## Monthly report

A recurring summary of adoption and risk: evaluations, trusted vs blocked,
policy block rate, security finding rate, cost per trusted result, per-agent
trust, any triggered alerts, and a recommendation to re-run the benchmark to
catch drift and new model versions.

## Alerts

Configurable thresholds, evaluated against your local metrics:

| Alert | Fires when |
|---|---|
| `high-security-finding-rate` | security finding rate exceeds the threshold |
| `high-block-rate` | policy block rate exceeds the threshold |
| `low-trust-rate` | trusted share drops below the minimum |

Thresholds live in `.codetrials/alerts.json`. `alerts list` shows the config and
any currently-triggered alerts; everything is computed from local history.
