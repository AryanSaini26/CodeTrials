# v4.3 product RFC — External Agent Trust Pilot Runtime

## Problem statement

CodeTrials can already verify an agent's identity, authority, and current security posture (v4.2),
but v4.2 signs everything with a **shared HMAC secret** — so the "relying party" and the "issuer" are
really the same trust domain. A real enterprise will not accept a passport it cannot verify
independently, and a real agent vendor will not share a signing secret with every customer. v4.3
closes that gap: a vendor signs an Assurance Passport with a **private key**, and an enterprise
verifies it with only the vendor's **public key**. No shared secret ever crosses the boundary.

v4.3 is a **bilateral pilot runtime**, not another horizontal platform. It exists to make one vendor,
one enterprise, and one protected action work end to end, so a paid pilot can be run.

## The two workflows

**Agent-vendor (issuer):** assess an agent with existing CodeTrials systems → bind the evidence into
an evidence manifest → mint a public-key-signed Assurance Passport v2 → publish issuer metadata and a
public key → optionally revoke.

**Enterprise (relying party):** import the vendor's public issuer metadata into a Trust Bundle →
receive an Admission Request for a specific action → independently verify the passport, evidence
freshness, delegated authority, and its own relying-party policy → admit / require approval / refuse
/ insufficient-evidence → issue a short-lived Action Permit on admit → enforce the permit at the
MCP or GitHub boundary → emit a signed Decision Receipt → revoke on posture change.

## North-star scenarios

- **GitHub:** an external coding-agent vendor's agent opens a PR that changes a workflow file. The
  enterprise's GitHub relying-party policy requires a stronger action profile for `workflow_change`;
  the passport only supports `github_pr_write`, so the decision is `refuse` (or `approval_required`),
  surfaced as a GitHub Check Run, with a signed Decision Receipt.
- **MCP:** the same agent requests a read-only MCP tool. Enterprise-managed OAuth authorizes the
  identity; CodeTrials independently admits the read-only action against a valid passport, issues a
  2-minute single-use permit, the MCP boundary consumes it, and a receipt is emitted. A later request
  for a mutating tool is refused because the passport lacks the `mcp_mutating_tool` profile.

## Trust boundaries

Vendor and enterprise are **separate trust domains** with separate storage roots and separate keys.
The vendor holds a private signing key and publishes only public material. The enterprise holds its
own signing key (for receipts/permits) and the vendor's *public* key. Neither can read the other's
private key. Identity/authorization (OAuth/OIDC/MCP-auth/enterprise IdP) stays **external**;
CodeTrials consumes verified summaries and adds assurance on top. The most restrictive result wins.

## Product boundaries

v4.3 **builds:** public-key Assurance Passport v2, issuer metadata + public-key discovery, enterprise
trust bundles, relying-party policies, action-specific admission, short-lived Action Permits, signed
Decision Receipts, MCP + GitHub enforcement adapters, revocation + replay protection, a
two-organization bilateral pilot lab, a pilot appliance + onboarding doctor, standalone verification,
and separate technical/commercial readiness gates.

v4.3 **does not build:** a new scanner or detector, a universal agent score, a compliance
certification system, a replacement for OAuth/OIDC/MCP-auth/Entra/Okta/SPIFFE, a certificate
authority, a global public agent registry, a generic API gateway, a blockchain, a billing system, a
broad hosted multi-tenant SaaS, a full A2A runtime, a marketplace, autonomous remediation, another
broad dashboard, or any fabricated customers/calls/pilots/revenue/ROI/testimonials/production usage.
A2A compatibility may be documented or represented through strict fixtures only.

## Success criteria

**Technical:** a vendor and enterprise operate as separate trust domains with no shared signing
secret; passport and receipt verify with only public material; admission is deterministic and
fail-closed; authority can only narrow; replay and revocation are enforced; no source-free privacy
violation; the standalone verifier verifies offline.

**Commercial proof (separate, human):** qualified vendor, qualified enterprise, a bilateral pair, a
signed scope, a paid invoice, a completed pilot, and a renewal/purchase decision. These are **never**
auto-generated; readiness reports them as warnings until explicit observed evidence is supplied.

## Failure / pivot conditions

If no vendor will sign a passport, or no enterprise will run admission against its own policy, the
wedge is wrong — pivot the protected surface or the buyer, not the amount of code. Building v4.4
before a paid bilateral pilot exists would repeat the v4.2→v4.3 lesson.
