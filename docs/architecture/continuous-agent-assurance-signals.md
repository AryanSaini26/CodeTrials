# v4.4 product RFC — Continuous Agent Assurance Signals + Trust Event Exchange

## Problem statement

v4.3 produces a point-in-time bilateral trust decision: a vendor signs an Assurance Passport and an
enterprise admits a specific action. But an agent's identity, authority, evidence, capabilities, tool
posture, or security status can change *after* admission. v4.4 answers: **when that happens, can every
relying party reduce or revoke access quickly and prove exactly why?**

## The recurring-value flow

```
vendor assurance evidence
  → signed trust-status event (Agent Assurance Event)
  → Security Event Token (RFC 8417), delivered over a Shared-Signals stream
  → enterprise receiver verifies independently
  → local relying-party policy re-evaluation
  → Action Permit attenuation or revocation
  → signed Signal Response Receipt
  → continuous assurance report
```

The vendor emits **one** standards-aligned event once. Multiple relying parties independently consume
it and apply their **own** local policies. The transmitter reports facts; it **must never** remotely
command an enterprise to grant access. The enterprise receiver always retains final local control,
and the most restrictive authoritative input wins.

## Actors and artifacts

- **Transmitter** — the vendor (or authorized operator) that detects a material posture change and
  emits a signed Agent Assurance Event.
- **Receiver** — the enterprise relying party that verifies the event and applies local policy.
- **Subject agent / vendor / relying party / Assurance Passport** — as in v4.3.
- **Agent Assurance Event** — a source-free trust-status fact (previous/current status, reason codes,
  passport/evidence/authority/agent-card hashes, action-profile categories).
- **Security Event Token (SET)** — the event as an RFC 8417 SecEvent JWT, signed with the v4.3
  signing-provider.
- **Stream** — a receiver-scoped Shared-Signals stream restricted to mutually supported event types
  and subjects.
- **Signal impact** — the local decision (`no_change` … `revoke_active_permits` … `suspend_issuer`)
  the receiver reaches; an *impact category*, never a remote command.
- **Signal Response Receipt** — the receiver's signed proof of what it decided and why.

## Standards direction

- **OpenID Shared Signals Framework 1.0** shapes for transmitter metadata and stream lifecycle.
- **CAEP 1.0** official events (session-revoked, token-claims-change, credential-change,
  assurance-level-change) used only where semantics match exactly.
- **RFC 8417** Security Event Tokens for the signed wire format.
- **CodeTrials extension events** (namespaced URIs) for agent-assurance facts CAEP does not cover
  (passport lifecycle, evidence-freshness, objective change, delegated-authority change, agent-card
  change, tool/MCP posture, conformance status, issuer-key compromise, evidence tampering). These are
  never presented as official OpenID standards.
- **MCP Enterprise-Managed Authorization** stays the authoritative identity/access gate; CodeTrials
  assurance is an additional gate. **A2A Agent Cards** are external inputs bound by verified hash;
  CodeTrials is not an A2A identity provider.

## Success criteria

**Technical:** detect a material posture change; emit a strict source-free event; sign it as a SET;
deliver over a standards-aligned stream; verify independently at the receiver; reject forged/replayed/
stale/reordered/conflicting events; apply local policy; re-evaluate or revoke affected permits; update
*local* trust status without altering the vendor passport; emit a signed response receipt; link it all
into a tamper-evident bundle; demonstrate through MCP and GitHub; bind A2A changes by hash; pass a
deterministic conformance + adversarial suite; render source-free in the frontend; preserve all v4.3.

**Commercial (separate, human):** one real vendor, one real enterprise, a signed pilot scope, a paid
invoice, a completed continuous-assurance pilot, and an annual purchase/renewal decision. Never
claimed from fixtures, demos, generated assets, readiness reports, or unpaid conversations.

## Explicit exclusions

Not an identity provider, control tower, SIEM, event bus, generic API gateway, certificate authority,
public registry, marketplace, billing system, blockchain, or universal agent score. No fabricated
customers, revenue, usage, savings, ROI, production, or standards-conformance claims.

## Failure & pivot

If no vendor will transmit assurance changes, or no enterprise will auto-re-evaluate access on a
signal, the recurring-value thesis is wrong — pivot the wedge, not the code volume. The next
milestone after technical readiness is a *paid pilot*, not v4.5.
