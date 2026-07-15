# Security workflow integrations

The Evidence Router previews destination-specific alerts, tickets, events, and incidents for the
tools security and engineering teams already use. Every preview is source-free and preview-first.

## Destinations

| Category | Destinations | What CodeTrials previews |
| --- | --- | --- |
| ChatOps | Slack | Block Kit alert preview + top-level text fallback |
| Ticketing | Jira, Linear, GitHub issue | ticket with remediation category + acceptance criteria |
| SIEM | Splunk HEC, Elastic ECS, Datadog | OCSF/ECS-normalized event previews |
| Incident response | PagerDuty, incident handoff | event with recommended response category |
| GitHub | check-run, PR comment, issue | reuses v3.3/v3.4 helpers; no live calls |
| Generic | webhook | source-free JSON body preview |

## Capability registry

`profiles.py` declares each destination profile's capabilities and constraints — which artifact
kinds it supports, whether it is preview-only, whether a live export requires confirmation, and the
**names** of the environment variables an operator would need to wire up a live transport. It stores
env-variable names only — never channels, project keys, service IDs, tokens, or URLs.

## Complement, not replace

CodeTrials produces the agentic-risk finding and its proof; the destination platform owns detection
storage, alerting, correlation, case management, and on-call. CodeTrials never becomes the system of
record, never stores destination state, and never runs a background delivery daemon. It does not
replace Splunk, Elastic, Datadog, Jira, Linear, GitHub, PagerDuty, Slack, or Okta.
