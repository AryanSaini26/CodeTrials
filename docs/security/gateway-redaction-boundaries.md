# Gateway redaction boundaries

## Never in public artifacts

source code, raw diffs, raw logs, raw traces, prompts, Slack/Jira/Linear text, PR/issue body text,
file paths, repo names, company names, usernames, emails, real secrets, secret values, hidden test
output, private comments, raw tool responses, raw terminal output, production URLs, customer data,
production telemetry, database rows, payment data, incident private notes, individual engineer
rankings, individual productivity scores.

## Allowed in public artifacts

agent/tool/server categories and identity hashes; credential-scope/permission categories; data
labels; risk/confidence buckets; policy/gateway/approval/quarantine/kill decisions; reason codes;
artifact hashes; proof signatures; redacted summaries.

## Enforcement

- Every public projection is a `to_dict()` of categories, labels, decisions, and hashes.
- DLP labels a payload by field **without emitting raw values**; each field is a key hash + label.
- The metadata scanner emits a `location_hash` + category/severity — never the matched text.
- Credential leases hash a synthetic fixture token; **no secret value is ever stored**.
- `find_forbidden_keys` guards every public artifact in tests and must return `[]`.
