# Migrating from CodeTrials v1.0 to v1.1

v1.1 adds the **Intelligence Network** layer on top of the v1.0 Enterprise Control
Plane. It is fully additive — nothing in v1.0 changes, and the Intelligence Network
is opt-in and local-first.

## What's new

- `codetrials intelligence` — contribution preview/validate/contribute/revoke/status,
  fingerprints, advisories, packs, update feed, simulate, drift, tenant, metrics,
  and an HTTP ingestion service (`intelligence serve`).
- `codetrials mitigate` — safe local remediations for advisories and findings.
- `codetrials agent releases` — agent version detection and conservative comparison.
- `codetrials farm` — continuous benchmark farm with signed results.
- `codetrials certify` — agent certification authority (CT-A..CT-F).
- `codetrials policy optimize` and `codetrials feedback` — policy optimizer and
  reviewer feedback loop.
- `codetrials consortium` — opt-in multi-company aggregation with minimum cohort.
- Intelligence dashboard pages under `/intelligence`, an Intelligence API, and
  Python/TypeScript SDKs.

## Upgrade steps

1. Pull v1.1 and run `uv sync --all-groups`.
2. No database migration is required. Intelligence data lives under
   `.codetrials/intelligence/` and is created on first use.
3. (Optional) Preview and opt in:
   ```bash
   codetrials intelligence preview latest
   codetrials intelligence contribute latest --consent
   ```
4. (Optional) Verify readiness:
   ```bash
   codetrials v1.1 readiness
   ```

## Privacy

The Intelligence Network never collects source code, diffs, prompts, logs, paths,
repo/company names, usernames, emails, secrets, or hidden test output. Contribution
is dry-run previewable, requires explicit consent, is revocable, and supports a
local-only tenant mode that shares nothing externally.

## Rollback

Because v1.1 is additive and opt-in, rolling back is simply reverting to the v1.0
release. Applied intelligence packs can be rolled back individually with
`codetrials intelligence rollback --pack <id>`.
