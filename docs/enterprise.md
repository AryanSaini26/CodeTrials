# Enterprise overview

CodeTrials is local-first and open source. There is no hosted backend, account,
or telemetry. This page answers the questions technical and security teams ask
before adopting it.

## Deployment model

- Runs entirely on your machine or CI runner.
- State lives under `.codetrials/` in your repo (SQLite history + artifacts).
- No source code, diffs, prompts, or results leave your environment by default.
- The only optional outbound call is GitHub PR mining (`--from-github`), which
  you trigger explicitly and which caches responses locally.

## Data

- See [data-handling.md](data-handling.md) for exactly what is stored and where.
- Secret-like values are scanned and redacted in memory before any artifact is
  written; secret-bearing worktrees are always cleaned.
- Static export is data-minimizing: it excludes prompts, task files, SQLite, and
  worktrees, and rejects symlinked/escaped sources.

## Isolation

- Default **worktree** mode isolates code changes per attempt.
- **Docker** mode adds process/environment isolation, `--network none`, and
  resource limits. See [sandboxing.md](sandboxing.md). Neither claims to contain
  deliberately malicious code.

## CI and gating

- `codetrials policy check` is a pass/block gate driven by `codetrials.policy.yaml`.
- The bundled GitHub Action and `init github-actions` make adoption a few lines.

## Not yet built (intentionally)

Authentication, RBAC/SSO, billing, multi-tenant cloud runners, hosted dashboards,
and compliance exports are out of scope until the local product is excellent and
teams ask for them. See [roadmap.md](roadmap.md).
