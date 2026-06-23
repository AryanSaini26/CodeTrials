# Changelog

## 0.3.0 — 2026-06-23

- Added default-on, recursively redacted JSONL traces for every agent attempt.
- Added CLI and dashboard execution timelines with traversal-safe artifact links.
- Added shared SQLite-backed comparison, reliability, flakiness, and tag-based trust profiles.
- Added editable generic, Codex, Claude Code, Cursor, and OpenHands presets plus `agentscope` alias.
- Added local GitHub Markdown export and a minimal-permission Actions workflow generator.
- Added containment-safe, sanitized offline static-site export with timelines and evidence.
- Preserved the v0.1 suite schema and compatibility messaging for v0.2 runs without traces.

## 0.2.0 — 2026-06-22

- Added repository-local SQLite run history and suite-run grouping.
- Added offline suite leaderboards plus `report`, `list runs`, and `show` commands.
- Added repeated attempts, explicit cost availability, and aggregate attempt statistics.
- Added secret-safe artifact redaction and dependency, test, CI, scope, and size findings.
- Added a four-agent deterministic safety demo and GitHub Actions artifact workflow.
- Added a localhost FastAPI/Jinja dashboard and safe worktree cleanup.
- Added architecture, scoring, security, CI, agent integration, and demo documentation.

## 0.1.0 — 2026-06-22

- Initial local-first evaluation engine with worktrees, shell agents, verification, diffs,
  scoring, findings, artifacts, and per-run HTML/JSON reports.
