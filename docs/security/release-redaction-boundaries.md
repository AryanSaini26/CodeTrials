# Release Redaction Boundaries

Every public release artifact (candidate, evidence context, risk profile, blast radius, plan,
gate result, monitor pack, telemetry summary, outcome, rollback plan, attestation, evidence
bundle, PR comment, check run, demo pack, dashboard page, API response) is constrained to a
public-safe vocabulary.

## Never included

```
source code            raw diffs            raw logs            raw traces
prompts                Slack/Jira/Linear    PR/issue body       file paths
repo names             company names        usernames           emails
real secrets           hidden test output   private comments    raw tool responses
raw terminal output    production URLs      customer data       session tokens
payment data           database rows        incident private notes
```

## Allowed

```
service category       route category       dependency category   risk bucket
blast-radius bucket    monitor category     SLO category          telemetry bucket
incident category      deployment strategy  decision              reason code
artifact hash          proof signature      redacted summary      evidence hash
```

## Enforcement

- Owner identifiers are hashed (`service_map`), never emitted as usernames or emails.
- Telemetry is reduced to signal categories with baseline/current buckets and a trend; no raw
  events, logs, or values are stored.
- The evidence collector projects each evidence kind to presence, a category/decision bucket,
  and a stable hash; raw evidence content is never carried.
- Provider adapters operate in fixture mode by default and never echo credentials or endpoints.
- Tests assert the forbidden tokens never appear in public artifacts, and the metrics module
  computes only real local counts — never fabricated production, customer, or revenue figures.
