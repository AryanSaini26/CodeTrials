# Skillchain redaction boundaries

## Never in public artifacts

source code, raw diffs, raw logs, raw traces, prompts, Slack/Jira/Linear text, PR/issue body text,
file paths, repo names, company names, usernames, emails, real secrets, hidden test output, private
comments, raw tool responses, raw terminal output, production URLs, customer data, session tokens,
database rows, payment data, incident private notes, individual engineer rankings, individual
productivity scores.

## Allowed in public artifacts

package/skill/playbook/permission categories; risk/compatibility/confidence buckets; conformance/
scan/install/advisory/revocation/signature statuses; reason codes; artifact hashes; proof signatures;
redacted summaries.

## Enforcement

- Every public projection is a `to_dict()` of categories, buckets, statuses, and hashes.
- The scanner emits a **`location_hash`** and a category/severity/count for each finding — never the
  matched raw text.
- Requirement/skill body text is referenced by `description_hash` / `body_hash` / `source_hash`.
- `find_forbidden_keys` (reused from `codetrials.rollout.evidence` via `codetrials.workgraph.common`)
  walks every public artifact in tests and must return `[]`.
