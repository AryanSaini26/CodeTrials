# Monitor Pack Format

A monitor pack declares what to watch after a release, expressed as public-safe categories and
buckets — never raw production endpoints, dashboards, or credentials.

## Layout

```
monitor-pack/
  manifest.json            # pack_id, release_candidate_id, monitor count + categories
  monitors.yaml            # monitor categories
  slo-assertions.yaml      # SLO assertions (bucket-relative)
  security-assertions.yaml # security assertions
  rollback-triggers.yaml   # conditions that should trigger a rollback decision
  README.md
```

## Monitor categories

```
error_rate            latency               availability
auth_failure_rate     payment_failure_rate  security_validation_regression
secret_leak_signal    egress_anomaly        dependency_error            database_error
```

## Derivation

Monitors are selected from the blast radius and risk factors: payment changes add
`payment_failure_rate`, auth changes add `auth_failure_rate`, public-API changes add
`availability`, database migrations add `database_error`, dependency changes add
`dependency_error`. Every pack includes `error_rate`, `latency`, `availability`, and
`egress_anomaly`, plus the security assertions.

## Commands

```bash
codetrials release-assurance monitor-pack latest --out monitor-pack/
codetrials release-assurance monitor-pack-validate monitor-pack/
codetrials release-assurance monitor-pack-explain monitor-pack/
```

The gate treats a missing monitor pack as `MONITOR_PACK_MISSING` (blocking) for sensitive
domains.
