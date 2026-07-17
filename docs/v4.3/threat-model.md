# v4.3 threat model

The Agent Trust Pilot Runtime admits a specific agent action across two trust domains. This model
lists the threats it defends against and how, plus explicit residual limitations.

## Adversaries & assets

- **Adversary:** a malicious or compromised agent/vendor, a network attacker, or a mis-configured
  relying party. **Assets:** the enterprise's protected surfaces (GitHub, MCP, CI, internal APIs)
  and the integrity of admission decisions.

## Threats defended (all fail closed)

| Threat | Defense |
| --- | --- |
| Forged passport | Ed25519 signature verified against the enterprise Trust Bundle |
| Type confusion (receipt as passport/permit) | Envelope v2 binds payload type into the signature |
| Algorithm substitution / `none` | Explicit algorithm allowlist; unknown fails closed |
| Unknown/revoked issuer or key | Trust Bundle resolution + immediate revocation |
| Expired / not-yet-valid passport | Time-bound verification |
| Tampered evidence | Evidence-manifest hash covers entries; mismatch invalidates |
| Confused deputy / privilege escalation | Delegation validation; a child only narrows its parent |
| Read authority used for mutation | Action profiles + `covers_action` mutation check |
| Permit replay | Atomic single-use `jti` ledger |
| Permit for another resource/action | Permit resource/audience/profile binding |
| Gateway bypass | Enforcement requires a valid permit; missing/mis-bound = bypass |
| Stale success after PR change | Pre-merge re-evaluation triggers |
| Posture degradation after admit | Posture events revoke the passport |
| Webhook spoof | X-Hub-Signature-256 constant-time verify + dedup (reused v3.4) |
| MCP authz bypass | Enterprise authz and assurance must both pass |

## Residual limitations

- The vendored Ed25519 is **not constant-time** (dev/pilot signing only); production key custody
  needs a hardened backend behind the signing-provider interface.
- CodeTrials trusts the *verified summaries* it is given by external identity/authorization systems;
  it does not re-verify OAuth/OIDC/MCP-auth itself.
- Attribution of a GitHub action to a specific agent is confidence-bucketed, not proven; unknown or
  hybrid authorship escalates to approval.
