# Enterprise Agent Security Gateway (v2.3)

CodeTrials Enterprise turns the **Agent Access Gateway** into a deployable, self-hostable
product for governing real AI coding agents that touch GitHub, MCP tool servers, CI, and
secrets workflows. It is a product/deployment layer over the Gateway — **not a new
subsystem** and **not a rebuild**.

## What it does

1. **Deploy** — generate Docker Compose and Helm bundles (`enterprise deploy bundle`).
2. **Configure integrations** — GitHub App manifest, GitHub event ingestion, MCP discovery,
   GitHub Actions CI ingestion, and a fixture secrets broker.
3. **Inventory** — build a unified, public-safe inventory of agents, repos (as buckets),
   MCP servers/tools, CI workflows, and secret scopes.
4. **Policy** — apply a buyer-ready profile (`observe-only`, `github-mcp-ci`,
   `strict-security`, `regulated-fintech`, `startup-default`).
5. **Evaluate** — run GitHub/MCP/CI/secrets events through the Gateway policy engine,
   blocking unsafe tool/data flows (e.g. secret-like data to a network tool).
6. **Prove** — record outcomes in a hash-chained audit log and bind them into a signed
   enterprise proof.
7. **Package** — produce a buyer report and a pilot package for design partners.

## Reuse (not rebuild)

- Decisions and reason codes: `codetrials.gateway.reasons`.
- Call model + policy engine: `codetrials.gateway.call`, `codetrials.gateway.policy.evaluate_call`.
- Data-flow control, attestation, permissions, credentials, metadata risk: `codetrials.gateway.*`.
- Proof signing and redaction: `codetrials.gateway.common` (HMAC + `find_forbidden_keys`).
- Store, dashboard, API, and SDK patterns mirror the Gateway exactly.

## Modules

`enterprise/`: `reasons`, `common`, `store`, `config`, `deploy`, `github_app`,
`github_events`, `github_agents`, `github_artifacts`, `mcp`, `mcp_calls`, `ci`,
`secrets_provider`, `inventory`, `policy`, `evaluate`, `simulation`, `audit_log`, `proof`,
`report`, `health`, `api`, `benchmark_suite`, `demo_fixture`, `pilot`.

## Non-goals

Not a hosted SaaS, not a general identity provider, not a full secrets manager, not a full
API gateway. No auto-merge, no auto-deploy, no real secrets stored, no live external calls
in tests. Local-first, fixture-first, deterministic, policy-governed, proof-backed,
privacy-safe, and confirm-gated.
