# v4.3 limitations (stated honestly)

- **Cryptography:** Ed25519 is the vendored public-domain RFC 8032 reference implementation —
  correct and deterministic but **not constant-time**, labelled development/pilot signing only, not
  for production private-key custody. A hardened backend can replace it behind the signing-provider
  interface without changing callers. Observed verification latency is well above the 50 ms
  engineering target and is reported honestly (targets separate from observed values).
- **Scope:** v4.3 is a bilateral pilot runtime, not an IdP, CA, OAuth/OIDC/MCP-auth replacement,
  public registry, generic gateway, or hosted SaaS. It verifies existing identity/authority; it does
  not issue them.
- **External authorization:** CodeTrials consumes verified source-free summaries of OAuth/enterprise
  authorization; it does not itself validate tokens.
- **Attribution:** GitHub action attribution is confidence-bucketed; unknown/hybrid authorship
  requires approval rather than claiming certainty.
- **Commercial proof is not technical readiness:** `codetrials v4.3 readiness` reports human
  commercial milestones (calls, qualified vendor/enterprise, signed scope, paid invoice, completed
  pilot, renewal) as warnings until explicit observed evidence is recorded; `commercially_proven` is
  impossible without it. No customers, calls, pilots, revenue, ROI, savings, testimonials, or
  production usage are ever fabricated.
