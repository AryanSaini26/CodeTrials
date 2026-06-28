# Context redaction boundaries

The Context Firewall hashes raw content and never places it in public artifacts.

## Never in public artifacts

source code, raw diffs, raw logs, prompts, Slack/Jira/Linear text, PR/issue bodies,
file paths, repo names, company names, usernames, emails, secrets, hidden test
output, private comments, raw tool responses, raw terminal output.

## Allowed in public artifacts

context class, trust level, action category, tool category, policy decision, reason
code, risk bucket, confidence bucket, hashes, redacted summaries, graph node ids,
graph edge types.

## Enforcement

- Intake produces a **structural** summary (class + size) and runs the secret scanner;
  secret-like content is marked `secret_context` and excluded.
- Public dicts (`to_public_dict`) drop raw fields.
- Intelligence contributions carry aggregate buckets only and pass two redaction
  guards plus the contribution-safe check.
- Regression tests assert poisoned payloads, secrets, and URLs never appear in graphs,
  proofs, reports, traces, or contributions.
