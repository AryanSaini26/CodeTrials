# Console privacy boundaries

The console is **source-free** by construction and summarizes only what existing areas already
redacted. Public artifacts must never include source code, raw diffs/logs/traces, prompts,
completions, Slack/Jira/Linear/PR/issue text, file paths, repo names, company names, usernames,
emails, real URLs, secrets, tokens, database rows, payment data, incident private notes, or
individual rankings/scores.

Allowed: agent category, agent identity hash, session/trace hash, event/source/tool/server/
permission/credential-scope categories, data labels, decision categories, risk buckets, privacy
decisions, incident categories, trust score buckets, gap categories, proof status, reason codes,
artifact hashes, proof signatures, redacted summaries, and confidence buckets.

`find_forbidden_keys` guards every console state, report, demo export, and API response. The console
display defaults to `show_only_public_safe_fields: true`.
