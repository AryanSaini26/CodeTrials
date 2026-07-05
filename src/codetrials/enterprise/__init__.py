"""CodeTrials Enterprise Agent Security Gateway (v2.3).

Productionizes the Agent Access Gateway (v2.2) into a deployable, self-hostable enterprise product
for governing real AI coding agents that touch GitHub, MCP tool servers, CI, and secrets workflows.
Local-first, fixture-first, deterministic, policy-governed, proof-backed, and privacy-safe: not a
hosted SaaS, not a general identity provider, not a full secrets manager, not a full API gateway.
Wraps and reuses the Gateway rather than rebuilding it.
"""

from codetrials.enterprise.evidence_room import EvidenceRoom, build_evidence_room

__all__ = ["EvidenceRoom", "build_evidence_room"]
