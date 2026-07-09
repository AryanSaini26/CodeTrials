# Unified Console (v2.9)

CodeTrials v2.9 adds **one unified console** that makes the existing backend understandable and
demoable. It is not another backend subsystem and not a separate dashboard per area — it **reuses
and summarizes** the artifacts every existing area writes to `.codetrials/<area>/latest`, and
presents five primary areas: **Setup, Sessions, Incidents, Trust, Evidence**.

> A security/platform team can open one console and understand setup, sessions, incidents, trust,
> evidence, and next actions — without exposing source code, prompts, raw logs, diffs, repo names,
> or secrets.

## Areas

- **Setup** — Pilot/Sensor/GitHub/webhook/MCP/CI/privacy/event-store/feed/readiness status.
- **Sessions** — source-free agent sessions (hashes, categories, risk buckets, decisions).
- **Incidents** — ADR incidents, critical-first, with response plan status and proof links.
- **Trust** — Trust Center score, coverage, gaps, frameworks, questionnaire readiness.
- **Evidence** — proofs (verified generically), event store, replay, exports.

## Workflow

`connect -> observe -> detect -> investigate -> trust -> evidence`, all local-first and source-free.

## Boundaries

The console does not detect (ADR does), score governance (Trust does), or enforce (Gateway does). No
SaaS, billing, RBAC, or SSO in v2.9.
