# Observability Fixture Adapters

CodeTrials imports post-release telemetry through fixture-first adapters and normalizes it into
the public-safe telemetry model (signal categories and baseline/current buckets only). No
adapter contacts a real backend by default.

## Providers

```
prometheus   datadog   grafana   sentry   honeycomb   new_relic   github_actions   custom_json
```

`custom_json` uses the CodeTrials telemetry model directly; the others accept a provider-shaped
fixture (`{"metrics": [{"name", "baseline_bucket", "current_bucket", "trend"}]}`) and map metric
names to signal categories (e.g. `http_error_rate` → `error_rate`, `issues` →
`security_validation_regression`).

## Commands

```bash
codetrials release-assurance observability providers
codetrials release-assurance observability doctor
codetrials release-assurance observability import telemetry.json --from custom-json
codetrials release-assurance observability import prometheus-metrics.json --from prometheus
```

`doctor` reports whether each provider would run in `fixture` or `live` mode; live mode is only
indicated when the provider's token environment variable is set, and even then imports are
read-only and disabled by default.

## Deployment providers

A parallel set of **deployment** provider adapters (`github_actions`, `gitlab_ci`, `vercel`,
`netlify`, `render`, `flyio`, `kubernetes`, `helm`, `argo_cd`, `custom`) is available under
`release-assurance providers`. They are fixture-only and never perform a real deployment by
default.

## Safety

Imported telemetry carries only signal categories, baseline/current buckets, and trends — never
raw logs, events, traces, customer data, or production identifiers. See
[release-redaction-boundaries.md](../security/release-redaction-boundaries.md).
