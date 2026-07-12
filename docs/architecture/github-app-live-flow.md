# GitHub App Live Flow

The live GitHub App flow is intentionally narrow: receive a GitHub event, verify it locally,
normalize it, run v3.3 Agentic Change Assurance, and produce source-free output that a pilot team can
review before enabling any live publishing.

## Profiles

- `observe-only`: read enough event context to produce local assurance artifacts.
- `comment-only`: add pull request comment permission for confirm-gated comments.
- `check-required`: add check-run permission for confirm-gated checks.
- `strict-gate`: combine check and comment permissions for CI gate pilots.

Every profile is least-privilege. Private key material, webhook secret values, tokens, source,
diffs, prompts, and logs stay outside CodeTrials artifacts.

## Publishing rule

Preview commands and generated workflows are dry-run by default. A live check or PR comment requires
an explicit `--confirm` path and a configured transport. Tests use fixtures/mocks only and must not
call the GitHub API.

## Persistence rule

Raw payloads are never persisted. The bridge stores delivery hashes, event categories, status
buckets, proof status, reason codes, and artifact hashes.
