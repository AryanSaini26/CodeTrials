# CodeTrials v3.2 — Design System

Dark graphite security-console feel. Premium, sharp, technical, not flashy. Rendered as one shared
CSS string by `src/codetrials/product/design.py` and embedded in every page.

## Color tokens

| Token | Hex | Use |
| --- | --- | --- |
| `--bg-primary` | `#070A0F` | page background |
| `--bg-secondary` | `#0B111A` | section background |
| `--panel` | `#101722` | cards |
| `--panel-elevated` | `#141D2B` | elevated cards |
| `--border` | `#263244` | thin borders |
| `--text-primary` | `#F4F7FB` | off-white text |
| `--text-secondary` | `#A7B1C2` | secondary text |
| `--text-muted` | `#657286` | muted text |
| `--cyan` | `#36E4FF` | proof / verified / accent |
| `--green` | `#38D996` | valid / safe |
| `--amber` | `#F5B849` | warning |
| `--red` | `#FF5C7A` | critical |
| `--violet` | `#9B7CFF` | rare accent |
| `--blue` | `#6EA8FE` | info |

## Semantic mapping

- Risk buckets: low → green, medium → amber, high → red-ish amber, critical → red, unknown → muted.
- Proof status: valid → cyan/green, invalid → red, missing → muted, unknown → muted.
- Privacy decision: accepted → green, rejected → amber (a *good* rejection is protective).

## Typography

- Headlines + body: system UI / Inter / Geist Sans stack (no web fonts — offline).
- Monospace: ui-monospace / JetBrains Mono / Geist Mono. **Monospace only for** hashes, proof IDs,
  trace IDs, event IDs, and command snippets.

## Component style

- Cards: `rounded-2xl`-equivalent (14px radius), 1px `--border`, subtle active-state glow only.
- Badges: small, clear, risk-colored, uppercase micro-label.
- Tables: dense, readable, hover state.
- Buttons: primary cyan, secondary ghost, dangerous red only for critical states.
- Backgrounds: subtle grid via CSS gradients; no purple AI gradients, no glassmorphism, no glow soup.
- Motion: subtle fade/slide, proof-verification pulse, graph focus. No bouncing, no parallax. All
  motion is CSS-only and respects `prefers-reduced-motion`.

## Layout

- Max content width ~1120px, generous vertical rhythm.
- Console: left nav, top status bar, main panel, right rail (recommended next action).
- Responsive: fluid down to 390px; nav collapses; tables scroll inside their own container.

## Anti-goals

Generic AI purple gradients, cartoon robots, fake logos/testimonials/revenue, heavy glassmorphism,
random glowing cards, vague "AI-powered everything" copy, separate dashboards per subsystem.
