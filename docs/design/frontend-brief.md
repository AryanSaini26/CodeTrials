# CodeTrials v3.2 — Frontend Brief

## Goal

Make CodeTrials look and feel like a serious technical startup product for AI coding-agent security.
The backend is already deep. v3.2 does **not** add another backend subsystem — it builds the
product experience that makes the existing backend understandable, impressive, and demoable.

## Core narrative

```text
connect -> observe -> detect -> investigate -> trust -> prove
```

## Signature visual — the CodeTrials Evidence Graph

```text
Agent -> Tool -> Permission -> Decision -> Incident -> Trust Gap -> Proof
```

Every page reinforces one unforgettable idea: an AI-agent action becomes a source-free trace, an ADR
detection, trust evidence, and a signed proof — without storing source code, prompts, raw logs,
diffs, repo names, URLs, or secrets.

## Stack decision (inspection result + chosen direction)

Inspection: this repository's backend is Python-first (`uv`, Typer CLI, FastAPI dashboard serving
inline HTML at `/app/*` and `/app/console/*`, plus static-HTML generators in `site/` and `market/`).
It had **no** Next.js / React / Tailwind / shadcn / React Flow / Playwright. Console/demo state lives
at `.codetrials/console/latest/*.json` and is exposed by `/api/console/v1/*` (FastAPI).

Chosen direction: **add a separate Next.js frontend** under `frontend/` as the professional
public/product layer. The existing FastAPI/static UI remains the internal/fallback dashboard and the
**source of truth**. The frontend **consumes existing APIs and demo artifacts only** — no Gateway,
ADR, Trust, Sensor, Launch, Market, proof-verification, readiness, or privacy logic is moved into
Next.js. Node 25 + npm are available and the registry is reachable, so the app builds and runs here.

Stack: Next.js App Router + TypeScript + Tailwind CSS + shadcn/ui-style primitives + Motion (framer)
+ React Flow (Evidence Graph) + Playwright (screenshot/QA). Backend verification (`uv run ruff/
pyright/pytest` + `release check`) stays green and untouched; the frontend adds its own `npm run
lint/typecheck/test/build`.

## Implementation map

New app `frontend/` (Next.js App Router):

| Path | Responsibility |
| --- | --- |
| `app/layout.tsx`, `app/globals.css` | Root layout, dark graphite theme, Tailwind tokens. |
| `app/page.tsx` | `/` landing page (hero, problem, how-it-works, previews, FAQ, CTA). |
| `app/demo/…` | `/demo`, `/demo/risky-agent-session`, `/demo/mcp-tool-risk` threat lab. |
| `app/console/…` | Polished `/console` + `setup/sessions/incidents/trust/evidence`. |
| `app/reports/page.tsx` | `/reports` sample report gallery. |
| `app/proof/page.tsx` | `/proof` public-safe proof viewer. |
| `app/docs/start-here/page.tsx` | `/docs/start-here` evaluator entrypoint. |
| `components/ui/*` | shadcn-style primitives (Button, Card, Badge, …). |
| `components/*` | RiskBadge, ProofChip, HashChip, SourceFreeBanner, StatusPill, AgentRiskGraph, ThreatTimeline, ProofViewer, etc. (see `component-inventory.md`). |
| `lib/design/tokens.ts` | Dark graphite design tokens. |
| `lib/data/*` | Source-free view models + bundled `local_demo` demo fixtures. |
| `lib/privacy.ts` | `assertSourceFree()` guard + forbidden/fake-claim lists. |
| `tests/*` (Vitest + Playwright) | route/component/privacy/fake-claim/screenshot tests. |

## Data source

The frontend renders from **bundled source-free `local_demo` fixtures** (`lib/data/*`) so it is
always demoable and works without the backend running, and can optionally fetch `/api/console/v1/*`
from the FastAPI backend when configured (`NEXT_PUBLIC_CODETRIALS_API`). Every view model is reduced
to allowed categories/buckets/hashes and validated by `assertSourceFree()`.

## Definition of done

Landing explains CodeTrials in <60s; hero obvious in 5s; `/demo` tells one risky-agent story from
tool call to proof; the Evidence Graph is impressive and understandable; console feels premium;
reports gallery and proof viewer make deliverables tangible; responsive; no forbidden data; no fake
claims; README/CHANGELOG updated; backend tests green; `v3.2 readiness` passes.
