# Integration export boundaries

The Evidence Router previews destination-specific alerts, tickets, and events; it does not deliver
them by default and it is not a SIEM/SOAR/ticketing platform.

## Preview-first

Every destination integration produces a **preview** first: a source-free artifact carrying a
payload hash and categories/buckets only. A preview is not a live send. Previews never contain
channel IDs, user IDs, project keys, team IDs, service IDs, routing keys, HEC tokens, API keys,
webhook URLs, repo names, SHAs, emails, or usernames.

## No live delivery by default

The Evidence Router never opens a real ticket, sends a real Slack/Jira/Linear/PagerDuty/SIEM/Datadog/
Elastic/Splunk/webhook event, makes a live external call in tests, auto-remediates, or auto-revokes
permissions. It never becomes the system of record and never runs a background delivery daemon.

## Secret handling

Live-export scaffolds resolve secrets by **environment variable name only**. The router checks
whether the named variables are present (a boolean) and never reads, prints, or persists their
values, and never stores destination identifiers.

## Complement, not replace

CodeTrials complements Splunk, Elastic, Datadog, Jira, Linear, GitHub, PagerDuty, Slack, and Okta —
it does not replace them. See [live-export-confirm-gates.md](live-export-confirm-gates.md) for the
dry-run/confirm gate.
