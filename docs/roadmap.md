# Roadmap

CodeTrials is the open-source, local-first reliability and security testing
platform for AI coding agents. The roadmap grows from an excellent local tool
toward team workflows — without getting ahead of the wedge.

## Shipped (local engine)

- Suite validation, planning, worktree isolation, scoring, artifacts, SQLite
  history, dashboard.
- Trace timelines + tamper-evident `trace verify`.
- Comparison, reliability, trust profiles, and drift across runs.
- Risk/security findings: secrets, test weakening/deletion, CI/dependency edits,
  auth/payment/infra changes, dangerous commands, large scope.
- Policy gate (`policy check/explain`) with warn/block modes.
- Baseline/reference validation and hidden checks (`public_pass_hidden_fail`).
- Oracle strength (mutation testing).
- Worktree and Docker sandboxes; parallel execution.
- Task mining from Git history and merged GitHub PRs.
- Real-agent presets, security packs, GitHub Action, static export, PR comments.
- `init`, `serve`, `rerun`, `replay`.

## Next (team workflows)

- Shared, queryable history across branches and machines.
- Trend dashboards (reliability/risk over time) and drift-based CI gates.
- Richer differential testing (probe agent vs reference behaviour).
- Deeper GitHub integration (auto-posting PR comments).

## Later (only when demanded)

- Optional hosted history and dashboards.
- Org-level trust profiles across many repos.
- Cloud runners for large agent × task × attempt matrices.
- SSO/RBAC and audit exports for enterprise.

## Explicit non-goals (for now)

Hosted SaaS, authentication, billing, RBAC, and multi-tenant cloud runners are
intentionally deferred until the local product is excellent and teams ask.
