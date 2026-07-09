# Sensor privacy boundaries

The sensor is **source-free** by construction. Public artifacts must never include source code, raw
diffs/logs/traces, prompts, completions, terminal output, tool responses, secrets, file paths, repo
names, company names, usernames, emails, real URLs, tokens, database rows, or payment data.

Allowed: agent/session/trace hashes, event/source/tool/server/permission/credential-scope
categories, data labels, decision categories, risk buckets, privacy decisions, export formats,
replay status, proof status, reason codes, artifact hashes, proof signatures, redacted summaries,
and confidence buckets.

Enforcement combines the shared `find_forbidden_keys` walker with value-level heuristics, run before
any store or export. Three profiles: `source_free` (default), `strict`, and `internal_demo`.
