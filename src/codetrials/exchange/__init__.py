"""Agent Trust Exchange (v4.2).

The zero-trust admission layer for AI agents: before an agent interacts with GitHub, CI, MCP tools,
internal developer systems, or another organization, CodeTrials verifies its identity, delegated
authority, current security posture, and signed assurance, then admits or rejects the specific
action and produces an independently verifiable receipt.

CodeTrials verifies identity and authority; it does not issue them. It is not an identity provider,
certificate authority, OAuth replacement, generic API gateway, service mesh, secrets manager, or
global public registry, and it never issues exact "safe agent" scores, security guarantees, or
compliance certifications. Public artifacts carry categories, buckets, hashes, reason codes, and
signatures only.
"""

from __future__ import annotations
