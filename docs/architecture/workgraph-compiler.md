# WorkGraph compiler

The compiler turns a structured requirement plus impact analysis into a dependency-aware WorkGraph
using **deterministic templates** — never a single LLM prompt.

## Requirement model

A requirement carries an objective category (feature/bugfix/migration/refactor/security_fix/
documentation/unknown), a risk domain (standard/auth/payment/ci/infra/security/data), a complexity
bucket, acceptance criteria, constraints, non-goals, a redacted `public_safe_summary`, an
`intent_hash`, and an opaque `raw_private_ref`. Raw requirement text is never stored in the public
artifact.

## Ambiguity guard

Before compilation, an ambiguity guard flags missing acceptance criteria, unclear scope, sensitive
domains without constraints, and unknown data/auth/release behavior. High-risk ambiguity requires
approval; low-risk ambiguity allows a draft graph with limitations.

## Template selection

Risk domain first (security → `security-fix`, auth → `auth-change`, payment → `payment-change`,
data → `database-migration`), then objective (bugfix, refactor, migration, documentation), then
feature (backend/frontend/fullstack by impact). Unknown objectives compile conservatively (still
`pr_firewall` + tests). Impact analysis elevates node guardrails for sensitive domains.

## Graph model

Nodes carry a type, task category, risk domain, hashed description, input/output/verification
contracts, guardrail profile, dependencies, retry/budget policies, and a status. Validation checks
node/edge types, missing dependencies, cycles, and forbidden keys. A topological order and DOT export
are available.
