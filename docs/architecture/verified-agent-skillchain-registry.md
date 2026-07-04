# Verified Agent Skillchain Registry (v2.1)

CodeTrials Skillchain is the **supply-chain security layer for AI-agent skills and WorkGraph
playbooks**. It answers one question:

> Can this agent skill or WorkGraph playbook be trusted, installed, executed, updated, and reused
> safely in this repo under this policy?

Skillchain sits **above** the WorkGraph Orchestrator (v2.0) and the AgentOps Control Plane. It does
not orchestrate work itself; it packages the *output* of a verified workflow (a playbook) or an
imported skill, and makes it safe to share and reuse.

## Wedge

```
Successful WorkGraph -> verified playbook -> skill/playbook package -> conformance checks ->
permission model -> provenance & signing -> compatibility analysis -> sandbox validation ->
registry publish/install -> advisory/revocation/update lifecycle -> org policy enforcement ->
Intelligence feedback
```

## Components

| Stage | Module |
| --- | --- |
| Package model | `manifest`, `package`, `skill_md`, `skillset` |
| Trust checks | `conformance`, `permissions`, `sbom`, `scanner`, `tools`, `compatibility`, `sandbox` |
| Signing | `provenance`, `proof` |
| Distribution | `registry`, `install`, `install_proof`, `versioning`, `advisory`, `policy` |
| Interop | `export` (Anthropic/Codex/AGENTS.md, MCP manifest, A2A card) |
| Feedback | `intelligence_link`, `metrics` |
| Surfaces | `api`, dashboard `/app/skillchain/*`, Python + TypeScript SDKs |

## Non-goals

No public hosted marketplace, no billing/SaaS, no auto-install of third-party skills, no auto-run of
installed skills, no global "this skill is safe" claim. Text instructions are never treated as
harmless. Local-first, private-registry-friendly, deterministic, signed, proof-backed,
policy-governed, and privacy-safe.

## Reuse (not rebuild)

Skillchain reuses the WorkGraph verified playbook compiler, evidence/proof models, redaction
utilities (`find_forbidden_keys`), HMAC signing (`CODETRIALS_AGENTOPS_KEY`), the AgentOps trust model
and Rollout safe-delegation matrix (compatibility signals), Runtime/Kernel/Context-Firewall/PR-
Firewall posture (sandbox validation), the Intelligence Network (aggregate-only), and the readiness
harness. See `docs/engineering/v2.1-verified-agent-skillchain-integration-map.md`.
