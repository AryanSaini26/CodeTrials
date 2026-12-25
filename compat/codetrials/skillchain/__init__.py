"""CodeTrials Verified Agent Skillchain Registry (v2.1).

A trusted skill/playbook supply-chain layer *above* the WorkGraph Orchestrator and the AgentOps
Control Plane. It makes AI-agent skills and WorkGraph playbooks safe to package, install, share,
audit, update, revoke, and reuse across repositories and organizations.

Local-first, private-registry-friendly, deterministic, signed, proof-backed, policy-governed, and
privacy-safe: no hosted marketplace, no billing/SaaS, no auto-install of third-party skills, no
auto-run of installed skills, and no global safety claims. Text instructions are never treated as
harmless. Reuses the verified playbook compiler, evidence/proof models, policy gates, redaction
utilities, and readiness patterns rather than rebuilding them.
"""

from __future__ import annotations
