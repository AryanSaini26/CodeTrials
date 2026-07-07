# ADR continuous monitoring

ADR generates schedule **configuration** only. It does not run background jobs — external CI (for
example GitHub Actions) drives execution. The highest supported conceptual cadence is hourly.

## Schedule config

```bash
codetrials adr schedule create --pack detection-pack.yaml --cadence hourly --out adr-schedule.json
codetrials adr schedule create --pack detection-pack.yaml --cadence daily  --out adr-schedule.json
codetrials adr schedule validate adr-schedule.json
codetrials adr schedule next adr-schedule.json --out next-run-plan.json
codetrials adr schedule github-actions-template --out .github/workflows/codetrials-adr.yml
```

Supported cadences: `hourly`, `daily`, `weekly`.

## External CI

The generated GitHub Actions template runs the ADR loop on a schedule and on manual dispatch:

```text
adr ingest all -> adr sessions build -> adr detect -> adr correlate
  -> adr incidents build -> adr score -> adr proof latest
```

## Not real-time

This is scheduled batch execution driven by external CI, not always-on real-time production
monitoring. ADR makes no live network calls and stores no secrets in public artifacts.
