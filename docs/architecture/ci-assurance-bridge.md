# CI Assurance Bridge

The CI bridge packages the live flow for GitHub Actions while reusing the v3.3 Agentic Change
Assurance engine. The generated workflow installs the locked environment, initializes the live
workspace, normalizes a fixture, runs assurance, writes source-free previews, and uploads artifacts.

## Modes

- `observe-only`: upload source-free assurance artifacts.
- `comment-only`: produce a dry-run PR comment preview.
- `check-required`: produce a dry-run check preview.
- `strict-gate`: fail CI unless assurance recommends `approve_with_evidence`.

## Safety defaults

- Publishing steps are dry-run by default.
- Live external actions require `--confirm` and are not present in the generated workflow.
- The workflow contains no tokens, private keys, source code, raw diffs, or raw GitHub payloads.
- Tests validate templates with fixtures/mocks only.

The bridge reports buckets and hashes only; it makes no customer, revenue, production, or compliance
claims.
