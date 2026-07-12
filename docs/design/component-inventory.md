# CodeTrials v3.2 — Component Inventory

All components are React (TypeScript) components in `frontend/components/`. Every component renders
only allowed categories/buckets/hashes and is covered by privacy/fake-claim tests. shadcn/ui-style
primitives live in `frontend/components/ui/`.

| Component | Props (conceptual) | Notes |
| --- | --- | --- |
| `RiskBadge` | `{ risk }` | low/medium/high/critical/unknown → colored micro-badge. |
| `ProofChip` | `{ status }` | valid/invalid/missing/unknown → cyan/red/muted chip. |
| `HashChip` | `{ value, label? }` | monospace, truncated hash with full value in title. |
| `StatusPill` | `{ label, value, tone }` | top-bar pills (source-free mode, privacy enforced, etc.). |
| `SourceFreeBanner` | `{}` | persistent "source-free mode active" banner. |
| `PrivacyBoundaryCard` | `{}` | what is never stored vs what is allowed. |
| `RecommendedActionRail` | `{ actions }` | right-rail next actions, severity-sorted. |
| `LandingHero` | `{}` | headline, subheadline, CTAs, live-looking console card. |
| `ProductConsolePreview` | `{ state }` | realistic console snapshot. |
| `ThreatTimeline` | `{ steps, activeStep, onSelect }` | clickable numbered timeline (Motion transitions). |
| `DemoStepPanel` | `{ step }` | what happened / why it matters / captured / refused / evidence. |
| `AgentRiskGraph` | `{ nodes, edges }` | React Flow Evidence Graph (Agent→…→Proof), node badges + hash chips, side panel. |
| `IncidentTimeline` | `{ incident }` | incident detection → response → proof timeline. |
| `TrustScoreCard` | `{ trust }` | score bucket, gaps, framework/questionnaire status. |
| `ReportCard` | `{ report }` | who uses it, what it proves, sample label, view CTA. |
| `ProofViewer` | `{ proof }` | status, artifact hashes, what it does/doesn't verify, JSON preview. |
| `EvidencePanel` | `{ evidence }` | proof grid, event-store/replay/export status, hash list. |
| `ConsoleShell` | `{ active, children }` | left nav, top status bar, main, right rail layout. |

## Shared primitives (`components/ui/`)

`Button`, `Card`, `Badge`, `Separator`, `Table` — shadcn/ui-style, Tailwind-tokened.

## Source-free contract

Components accept only view models already reduced to categories/buckets/hashes by `lib/data/*`.
They never receive or render raw content. `lib/privacy.ts#assertSourceFree()` guards view models;
tests scan rendered output for forbidden substrings and fake-claim phrases.
