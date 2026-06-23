# Architecture

CodeTrials is a local-first Python application. The target repository owns all runtime state under
`.codetrials`; no source code or run evidence is uploaded by CodeTrials.

```text
Suite YAML → Pydantic validation → execution planner
           → suite run + SQLite row
           → detached Git worktree per agent/task/attempt
           → trace session → setup → agent → diff → verification → risk → score
           → redacted JSONL + per-run artifacts + normalized database records
           → comparison + reliability + trust projections
           → CLI/report/dashboard/Markdown/static export
```

The planner applies suite defaults, task overrides, CLI agent filters, and attempt precedence.
The orchestrator owns lifecycle and failure isolation. Each child run receives its own detached
worktree and artifact directory; a failed run cannot abort later matrix entries.

SQLite stores queryable summaries at `.codetrials/codetrials.db`. Large evidence remains on disk
under `.codetrials/runs/<suite-run-id>/`. Database rows point to artifacts rather than duplicating
patches, logs, or all trace events. Attempt-local `trace.jsonl` is the chronological source of
truth; its monotonic sequence remains authoritative if wall-clock timestamps tie. `PRAGMA
user_version` controls additive schema migration, including v0.3 task tags.

Per-run HTML/JSON reports are generated before the suite-level aggregate. Neutral analysis models
load SQLite joins once and are reused by CLI, suite reports, dashboard, Markdown, and static export.
The FastAPI/Jinja dashboard remains a thin localhost reader; static export copies only allowlisted,
contained, re-redacted text evidence and generates relative offline links.

## Storage ownership

- `.codetrials/codetrials.db`: suite/attempt summaries, checks, changed files, findings, cost, tags.
- `.codetrials/runs/<suite-run-id>/`: immutable-style reports and child attempt evidence.
- `.codetrials/worktrees/<suite-run-id>/`: ephemeral change isolation, removed by default.
- `trace.jsonl`: ordered observability events; not duplicated wholesale in SQLite.
- User-selected export directories: sanitized copies only; never SQLite or worktrees.
