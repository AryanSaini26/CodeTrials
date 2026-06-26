# Migrating from v0.10 to v1.0

CodeTrials v1.0 adds the Enterprise Control Plane on top of the v0.10 Runtime
layer. The migration is **additive** — no breaking changes to existing commands,
schemas, or stored data.

## What changed

- New command groups: `control-plane`, `agents inventory`, `enforcement`,
  `owners`, `attest`, `ai-sbom`, `board`/`ciso`/`engineering`, `funding`,
  `market`, `acquisition`, `fundraising`, `adoption`, `data-contribution`,
  `backup`/`restore`, `v1`, `changelog`.
- New local stores under `.codetrials/` (discovery, agent inventory, fundraising).
  These are created on demand; existing databases are untouched.

## Steps

1. `uv sync --all-groups`
2. `uv run codetrials v1 readiness` — confirm the checklist is green.
3. (Optional) `uv run codetrials backup create --out backup.zip` before upgrading.
4. Existing runtime sessions, history, policy packs, and reports keep working.

## Compatibility

- History schema and runtime tables are unchanged.
- Policy packs and the runtime policy format are unchanged.
- The Runtime SDK/API are unchanged.

No data migration is required.
