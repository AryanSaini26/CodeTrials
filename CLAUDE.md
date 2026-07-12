# CodeTrials — Contributor & Agent Guide

CodeTrials is a local-first, source-free reliability and security platform for AI coding agents. It
is Python-first (`uv`, Typer CLI, FastAPI dashboard, Python-generated static HTML). There is no
Node/React build; the "frontend" is Python-generated HTML.

## Verify after every change

```bash
uv run ruff check .
uv run pyright
uv run pytest
uv run codetrials release check
```

Keep the tree green before moving on. Match the surrounding code's style, typing, and idioms.

## Frontend rules (v3.2 product experience)

The product experience is a **separate Next.js app in `frontend/`** (App Router + TypeScript +
Tailwind + shadcn/ui + Motion + React Flow + Playwright). The Python/FastAPI backend is unchanged and
remains the source of truth; the frontend **consumes existing APIs and bundled source-free demo
artifacts only** — never move Gateway/ADR/Trust/Sensor/Launch/Market/proof/readiness/privacy logic
into Next.js. The existing FastAPI/static UI stays as the internal/fallback dashboard. See
`docs/design/` for the brief, design system, narrative, component inventory, visual QA checklist, and
source-free UI rules.

Frontend verification (in `frontend/`): `npm run lint`, `npm run typecheck`, `npm run test`, `npm run
build`. Backend verification is unchanged (`uv run ruff/pyright/pytest` + `release check`).

- **Product clarity before visual polish.** The landing page must explain CodeTrials in under 60
  seconds; the hero must be obvious in 5 seconds.
- **Use the narrative:** `connect → observe → detect → investigate → trust → prove`. The signature
  visual is the Evidence Graph: `Agent → Tool → Permission → Decision → Incident → Trust Gap →
  Proof`.
- **Never show forbidden private data** (see `docs/design/source-free-ui-rules.md`): no source code,
  diffs, logs, traces, prompts, completions, tool responses, file paths, repo names, company names,
  usernames, emails, URLs, secrets, or tokens. Render only categories, buckets, hashes, reason
  codes, and signatures. Every page shows a source-free banner and a visible `local_demo`/`sample`
  label.
- **Never add fake claims:** no fake customers, logos, testimonials, revenue, production usage, or
  compliance/certification claims.
- **Prefer reusable components** from `product/components.py`; do not duplicate markup.
- **Run visual QA after each major page** against `docs/design/visual-qa-checklist.md`. Mechanizable
  checks are enforced by `tests/test_product_*.py`.
- **Design tokens** come from `product/design.py` (dark graphite palette). Monospace only for hashes,
  proof/trace/event IDs, and command snippets.

## Milestones

Each milestone ships a `codetrials vX.Y readiness` command with JSON/MD/HTML reports. v3.2 adds
`codetrials product build|serve` and `codetrials v3.2 readiness`.
