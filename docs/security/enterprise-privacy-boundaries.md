# Enterprise privacy boundaries (v2.3)

Every public artifact is checked by `find_forbidden_keys` and by tests.

## Allowed

Org/repo buckets; agent/tool/server/integration/credential-scope/permission categories; data
labels; risk buckets; policy/gateway decisions; audit-event categories; reason codes; artifact
hashes; proof signatures; redacted summaries; confidence buckets.

## Never included

Source code, diffs, logs, traces, prompts, Slack/Jira/Linear/PR/issue text, file paths, repo
names, company names, usernames, emails, real secrets, secret values, session tokens, customer
data, production URLs, database rows, payment data, incident private notes, and individual
engineer rankings or productivity scores.

## Enforcement

The same signing/redaction boundary as the Gateway (`codetrials.gateway.common`) is reused, so
privacy is defined once across AgentOps, WorkGraph, Skillchain, Gateway, and Enterprise.
