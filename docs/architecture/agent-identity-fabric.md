# Agent Identity & Authorization Fabric (v3.6)

The Agent Identity & Authorization Fabric is the **source-free authorization evidence layer** for AI
coding agents. It answers one question and proves the answer:

> Was this AI coding agent authorized to perform this task with these tools and permissions at this
> time, and can we prove why?

## What it is — and is not

It is not an IAM/SSO/PAM provider. It does not replace Okta, Microsoft Entra, HashiCorp
Vault, Delinea, CyberArk, or cloud IAM. It complements them by turning agent identity, delegation,
scope, and temporal validity into a signed, source-free **evidence** artifact you can attach to a
change, a pull request, or an audit trail.

It does not build SSO, an RBAC/ABAC/ReBAC platform, a secrets manager, a PAM product, hosted SaaS, or
billing. It never grants real access and never auto-revokes real access — access review and
revocation are **dry-run and confirm-gated**, and even a confirmed revocation only records intent for
an out-of-band operator; no live external call is ever made.

## The pipeline

```
Agent → Claim → Delegation → Envelope → Scope → Temporal → Policy → Evidence → Proof
```

1. **Agent identity registry** (`agents.py`) — hashes agent/session/artifact identifiers and maps
   provider, runtime, owner, credential scope, supervision, persistence, and attestation to
   categories and buckets. Real names, emails, usernames, provider account IDs, org/repo names,
   URLs, and secrets are dropped at ingest and fail validation if present.
2. **Identity claims** (`claims.py`) — OIDC / workload-identity / attestation claims as freshness,
   confidence, attestation, and signature-status buckets. Missing, stale, or tampered claims become
   risk signals.
3. **Delegation chain** (`delegations.py`) — who or what delegated authority, with recursive and
   overbroad delegation represented as risk buckets, plus a source-free DOT export.
4. **Authorization envelope** (`authorization.py`) — the core artifact: task/tool/MCP/GitHub/CI/
   credential/data scope buckets, a time window, an approval status, and links to change, MCP-BOM,
   and Gateway decision hashes.
5. **Scope risk** (`scopes.py`) — overbroad, secret-adjacent, unbounded, and write-without-review
   scope-risk categories with a worst-risk bucket.
6. **Temporal validity** (`temporal.py`) — expired, stale, orphaned, or persistent-unbounded
   authorizations, from buckets only — no timestamps or dates.
7. **Policy engine** (`policy.py`) — the decision core. Consumes the envelope, scope, temporal
   validity, claims, and delegation chain and produces one recommendation
   (`allow_with_evidence`, `require_human_approval`, `deny_until_fixed`, `revoke_or_rotate`,
   `insufficient_evidence`) with a decision state and reason codes. Profiles (`default`, `strict`,
   `lenient`) tune strictness.
8. **Access review & revocation** (`access_review.py`, `revocation.py`) — a periodic, dry-run
   review and a confirm-gated revocation plan. Recommends only.
9. **Evidence bundle & proof** (`evidence.py`, `proof.py`) — the evidence bundle keys the required
   and optional artifacts by hash; the HMAC-signed proof attests the bundle hash and the decision.
   It is verified generically (pop the signature, recompute over the canonical payload), exactly
   like every other CodeTrials area's proof.

## Source-free invariant

Every persisted or served artifact contains only categories, buckets, hashes, reason codes, and
signatures. The shared `find_forbidden_keys` helper and the identity `privacy.py` guard reject raw
identity keys, forbidden private substrings, secret-like values, and unsupported public (fake)
claims. See [agent-identity-privacy-boundaries.md](../security/agent-identity-privacy-boundaries.md).

## Feeds into existing systems

The decision projects into source-free feeds for Gateway, MCP Trust, Change Assurance, Live, Trust
Center, ADR, AgentOps, and WorkGraph (`feeds.py`). These are read-only evidence projections — they
never grant or revoke real access and never rebuild the target systems.

## Surfaces

- **CLI**: `codetrials identity …` (config, agents, claims, delegations, authorization, scope,
  temporal, access-review, revocation, policy, evidence, proof, report, feed, demo, privacy-check),
  `codetrials identity-benchmark …`, and `codetrials v3.6 …`.
- **API**: `/api/identity/v1/*` (health, report, latest, feeds, proof/verify).
- **SDK**: `codetrials_identity.IdentityClient` over local or remote transports.
- **Frontend**: the `/identity` area with an interactive Identity Graph.
