"""CodeTrials Continuous Agent Assurance Signals + Trust Event Exchange (v4.4).

Turns v4.3 point-in-time Assurance Passports into continuously updated trust relationships. A vendor
transmitter detects a material change in an agent's security posture and emits one signed,
standards-aligned Agent Assurance Event (an RFC 8417 Security Event Token over an OpenID
Shared-Signals stream). Multiple enterprise receivers verify it independently and apply their
**own** local relying-party policy to attenuate or revoke access, with a signed Response Receipt.

The transmitter reports *facts*; it never remotely commands an enterprise to grant access. The
receiver always retains final local control, and the most restrictive authoritative input wins. This
package reuses the v4.3 signing provider, policy engine, replay ledger, revocation model, permits,
passport verification, MCP/GitHub enforcement, and privacy guard — it does not duplicate them. It is
not an identity provider, control tower, SIEM, event bus, gateway, CA, registry, or universal score.
"""
