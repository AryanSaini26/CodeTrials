# AgentOps Redaction Boundaries

AgentOps artifacts are public-safe by construction. This document is the authoritative list of what
may and may not appear in any public AgentOps artifact.

## Never in public artifacts

```
source code
raw diffs
raw logs
raw traces
prompts
Slack text
Jira text
Linear text
PR body text
issue body text
file paths
repo names
company names
usernames
emails
real secrets
hidden test output
private comments
raw tool responses
raw terminal output
production URLs
customer data
session tokens
database rows
payment data
incident private notes
```

## Allowed in public artifacts

```
task category
agent category
risk bucket
complexity bucket
guardrail profile
pass/fail status
cost bucket
latency bucket
variance bucket
review burden bucket
routing decision
monitor decision
intervention decision
reason code
artifact hash
proof signature
redacted summary
evidence hash
confidence bucket
```

## Enforcement

- File and command names are reduced to category buckets at ingestion (`categorize_path`), never
  retained.
- Task titles/labels are reduced to keyword and label buckets.
- Every module exposes `to_dict` projections limited to the allowed set; `find_forbidden_keys`
  and per-module privacy tests assert no forbidden key appears.
- `raw_private_ref` is an opaque hash pointing to local-only detail; it never contains raw data.
- The Intelligence contribution is aggregate-only bucket tallies, checked by
  `contribution_is_aggregate_only`.
