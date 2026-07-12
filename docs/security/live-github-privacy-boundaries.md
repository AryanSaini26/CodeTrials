# Live GitHub Privacy Boundaries

CodeTrials v3.4 is source-free. Live GitHub and CI pilot artifacts may contain hashes, categories,
buckets, reason codes, recommendations, proof status, and generated template text. They must not
contain source code, raw diffs, raw GitHub payloads, prompts, completions, logs, repo names, URLs,
identities, secret values, or customer data.

## Guardrails

- Managed live artifact writes run through recursive public-artifact privacy checks.
- Raw payload keys such as `body`, `raw_payload`, `raw_diff`, `patch`, and `prompt` are rejected.
- Secret environment variable names may appear in config, but actual secret values are rejected.
- Public artifacts reject unsupported customer, revenue, production, and compliance claims.
- Output paths must stay within the selected managed live root and must not traverse symlink escapes.

## Test boundary

All live bridge tests use fixtures or mocked transports only. No live GitHub API calls are made in
tests. Publishing remains dry-run by default, and live external actions require `--confirm`.
