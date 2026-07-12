# Live Pilot Demo Script

This script demonstrates the v3.4 Live GitHub + CI Pilot Bridge without live network calls.

1. Explain that v3.4 reuses the v3.3 Agentic Change Assurance engine.
2. Generate a least-privilege GitHub App manifest:
   `codetrials live github app manifest --profile observe-only --out manifest.json`
3. Verify and normalize the signed fixture:
   `codetrials live webhook replay-fixture --from fixtures/live/github/pull-request-opened.json`
4. Run source-free assurance:
   `codetrials live assurance run --event .codetrials/live/latest/normalized-event.json`
5. Render dry-run check and PR comment previews.
6. Generate the CI bridge workflow:
   `codetrials live ci github-actions generate --mode strict-gate`
7. Run the deterministic benchmark:
   `codetrials live-benchmark run all --out .codetrials/live-benchmarks/latest`
8. Package the pilot handoff:
   `codetrials live pilot package --out live-pilot-package`

Say clearly: no raw payloads are persisted, tests use fixtures/mocks only, publishing is dry-run by
default, `--confirm` is required for live external actions, and the demo makes no customer, revenue,
or compliance claims.
