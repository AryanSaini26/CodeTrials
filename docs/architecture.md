# Architecture

CodeTrials is a local-first Python application. The target repository owns all runtime state under
`.codetrials`; no source code or run evidence is uploaded by CodeTrials.

```text
Suite YAML → Pydantic validation → execution planner
           → suite run + SQLite row
           → detached Git worktree per agent/task/attempt
           → setup → agent → verification
           → diff → secret redaction → risk → score
           → per-run artifacts + database records
           → suite leaderboard/report → local dashboard
```

The planner applies suite defaults, task overrides, CLI agent filters, and attempt precedence.
The orchestrator owns lifecycle and failure isolation. Each child run receives its own detached
worktree and artifact directory; a failed run cannot abort later matrix entries.

SQLite stores queryable summaries at `.codetrials/codetrials.db`. Large evidence remains on disk
under `.codetrials/runs/<suite-run-id>/`. Database rows point to artifacts rather than duplicating
patches and logs. `PRAGMA user_version` controls additive schema migration.

Per-run HTML/JSON reports are generated before the suite-level aggregate. The dashboard is a thin
FastAPI/Jinja reader over SQLite and local artifacts; it does not create a second source of truth.

