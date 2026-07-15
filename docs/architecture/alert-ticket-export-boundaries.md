# Alert/ticket export boundaries (v3.8)

CodeTrials builds source-free alert and ticket *previews* and dry-run, confirm-gated export
scaffolds. It is not SIEM/SOAR/ticketing: it never opens a real ticket, sends a real event, or calls
an external service.

## Export profiles

`slack`, `jira`, `linear`, `github_issues`, `pagerduty`, `splunk`, `elastic`, `datadog`,
`generic_webhook`.

## How it works

Previews carry categories and buckets only — alert/ticket category, severity/priority bucket,
snapshot hash, remediation categories. They never carry destinations, webhook URLs, channels, or
tokens. `export()` returns a dry-run scaffold by default; even when nominally confirmed it only
records the intent of a source-free payload for an out-of-band transport — it makes no network call.

```console
codetrials control-tower alerts preview --profile security-team --out alert-preview.json
codetrials control-tower alerts export --profile slack --dry-run
codetrials control-tower alerts export --profile slack --confirm
codetrials control-tower tickets preview --profile engineering --out ticket-preview.json
codetrials control-tower tickets export --profile jira --dry-run
```

Categories and buckets only. No live delivery, ever. See
[control-tower-export-boundaries.md](../security/control-tower-export-boundaries.md).
