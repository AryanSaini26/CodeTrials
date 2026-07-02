# Incident Provider Fixtures

Incident provider integrations in v1.7 are fixture-first. Providers such as PagerDuty, Rootly,
incident.io, Opsgenie, Slack, Jira, Linear, GitHub Issues, and custom JSON produce sanitized
incident fixture records for local analysis.

Adapters should translate provider data into public-safe incident signals and bucketed evidence.
They must not copy raw provider payloads, private messages, tokens, customer fields, or production
logs into CodeTrials artifacts.

This design keeps local demos reproducible and avoids claiming hosted incident-management
coverage.

