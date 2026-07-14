# Agentic Exposure Management (v3.7)

Agentic Exposure Management is the **source-free exposure graph and blast-radius simulator** for AI
coding agents. It answers one question and proves the answer:

> What can this AI coding agent reach, what damage could it cause, which controls stop it, what
> should we fix first, and can we prove the answer?

## What it is — and is not

CodeTrials is the source-free agentic exposure evidence layer. It is not a cloud attack-path
management clone, a vulnerability/secrets/SAST/SCA scanner, or an IAM/SSO/PAM product. It does not
replace Wiz, Orca, Prisma Cloud, or CNAPP tooling, and it does not replace Okta, Microsoft Entra,
HashiCorp Vault, Delinea, or CyberArk. It never scans real cloud accounts, identity providers, or
external networks; it never generates exploit payloads; and it never auto-applies remediation or
auto-revokes real permissions.

Where existing tools scan code and cloud, CodeTrials reasons over the *agentic* evidence graph the
earlier milestones already produce:

- v3.3 proves whether an AI-agent-authored software change process was trustworthy.
- v3.4 puts that proof into GitHub/CI.
- v3.5 proves whether MCP tools and servers are trustworthy enough for agents to use.
- v3.6 proves whether the agent itself and its delegated authority were valid, scoped, fresh,
  reviewable, and revocable.
- **v3.7 shows the complete source-free exposure graph and simulates blast radius before an agent,
  tool, token, or authorization path causes damage.**

## The pipeline

```
Agent → Delegation → Credential → MCP Tool → GitHub/CI → Change → Control → Proof
```

1. **Exposure graph** (`graph.py`) — source-free nodes and edges built from the existing systems'
   already-source-free artifacts via 13 adapters (`adapters.py`).
2. **Path enumeration** (`paths.py`) — bounded-depth risky paths from agent/delegation sources to
   sink nodes.
3. **Blast-radius simulator** (`simulate.py`) — safe, deterministic, non-exploitative reachability
   for ten scenarios.
4. **Control choke points** (`chokepoints.py`) — the controls that cut the most risky paths, ranked
   by bucketed impact.
5. **Counterfactual policy simulator** (`policy_sim.py`) — before/after blast radius for a policy
   change, without applying it.
6. **Scorecard** (`scorecard.py`) — 11 exposure/coverage dimensions as buckets, never exact scores.
7. **Remediation planner** (`remediation.py`) — a dry-run, confirm-gated plan that never changes
   real systems.
8. **Evidence bundle & proof** (`evidence.py`, `proof.py`) — a source-free evidence bundle and an
   HMAC-signed exposure proof, verified generically.
9. **Reports, feeds, API/SDK, frontend** — buyer/PR/CI artifacts, read-only feeds into existing
   systems, `/api/exposure/v1/*`, and the `/exposure` frontend area.

## Source-free invariant

Every persisted or served artifact carries only categories, buckets, hashes, reason codes, and
signatures. The shared `find_forbidden_keys` guard and the exposure `privacy.py` guard reject raw
labels, cloud/IAM identifiers, secret-like values, and fake claims. See
[exposure-privacy-boundaries.md](../security/exposure-privacy-boundaries.md).

See also: [agentic-exposure-graph.md](agentic-exposure-graph.md),
[blast-radius-simulator.md](blast-radius-simulator.md),
[control-choke-points.md](control-choke-points.md),
[counterfactual-policy-simulator.md](counterfactual-policy-simulator.md), and the
[integration map](../engineering/v3.7-agentic-exposure-integration-map.md).
