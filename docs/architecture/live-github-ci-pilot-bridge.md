# Live GitHub + CI Pilot Bridge

CodeTrials v3.4 wraps the existing v3.3 Agentic Change Assurance engine for live GitHub and CI
pilots. The bridge must not and does not create a second assurance engine; in implementation terms,
v3.4 teams do not create a second assurance engine. GitHub events are verified, normalized into
source-free buckets and hashes, adapted into v3.3 change records, evaluated by the existing policy,
and rendered as dry-run check/comment artifacts.

## Control flow

1. GitHub App or Actions input arrives as a webhook fixture, request, or CI event.
2. The live bridge verifies signatures when a secret is configured.
3. Raw event bodies are normalized immediately into source-free categories, buckets, and hashes.
4. The v3.3 assurance path produces policy decisions, evidence bundles, and proofs.
5. The bridge renders GitHub check previews, PR comment previews, CI templates, benchmark results,
   and pilot packages.

## Boundaries

- Source-free means no source code, raw diffs, raw payloads, prompts, logs, repo names, URLs,
  identities, or secrets are persisted in public live artifacts.
- GitHub App permissions are least-privilege for the selected profile.
- Live publishing is dry-run by default.
- `--confirm` is required for live external actions.
- Tests use fixtures and mocked transports only; no live GitHub calls are made in tests.
- CodeTrials does not make compliance, customer, or revenue claims from these pilot artifacts.
