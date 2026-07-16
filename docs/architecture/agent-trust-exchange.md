# Agent Trust Exchange — architecture

The **Agent Trust Exchange** is CodeTrials' zero-trust admission layer for AI agents. Before an agent
touches GitHub, CI, MCP tools, an internal developer API, or another organization's systems, the
exchange verifies identity, delegated authority, and current security posture, then admits or refuses
the *specific action* and hands back a signed, independently verifiable receipt.

The exchange **verifies; it does not issue**. It is not a new identity provider, certificate
authority, OAuth replacement, generic API gateway, service mesh, secrets manager, blockchain, global
public registry, payment network, or consumer-agent platform.

## The three questions

- **Identity — who is this agent?** Verified from a *presented credential* (OIDC/JWT, SPIFFE
  JWT-SVID/X.509-SVID, DID-web, capability token, MCP auth, or a CodeTrials identity), never a raw
  token. See [`credentials.py`](../../src/codetrials/exchange/credentials.py).
- **Authority — what was it allowed to do?** Normalized from external grants/scopes into a
  source-free authority envelope, with delegation-chain and attenuation checks. See
  [`authority.py`](../../src/codetrials/exchange/authority.py).
- **Assurance — is it currently trustworthy enough to admit?** The **Assurance Passport** composes
  existing CodeTrials evidence (contracts, identity health, trust, MCP, exposure, change, live,
  gateway, control tower) into a posture. See [`passport.py`](../../src/codetrials/exchange/passport.py).

Identity proves *who*; authority proves *what*; the Assurance Passport proves whether the agent is
**currently** trustworthy enough to admit.

## The admission pipeline

`connect → observe → detect → investigate → trust → prove`

1. **Verify credential** → source-free identity result.
2. **Normalize authority** → authority envelope covering capability categories.
3. **Mint Assurance Passport** → short-lived signed posture over composed evidence.
4. **Admit** one action against a **Relying-Party Policy** → Admission Decision
   (`allow`/`require_approval`/`deny`/`insufficient_evidence`) plus a signed **Decision Receipt**.
5. **Issue a Short-Lived Action Permit** for an `allow`, and **enforce** it at a gateway (MCP proxy,
   GitHub app, CI admission, sidecar) with **bypass detection**.
6. **Federate** the decision across organizations with signed **Trust Bundles** and portable
   **Cross-Organization Assurance Proofs**.
7. **Feed back**: as posture degrades (contract breach, control-tower incident, stale evidence),
   outstanding permits are revoked and future admissions narrow.

Every gate **fails closed**: a missing, invalid, expired, revoked, tampered, replayed, or
out-of-audience input can only narrow a decision, never widen it. The most restrictive contributing
decision always wins.

## Source-free by construction

Public artifacts carry categories, buckets, hashes, reason codes, and signatures only. They never
contain raw prompts, tool arguments, source code, diffs, repository names, URLs, identities, emails,
usernames, secrets, tokens, or raw credentials. The exchange never emits an exact "safe agent" score,
a security guarantee, or a compliance certification.
