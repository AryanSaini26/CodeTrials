"""Secret finding verifier (enriched in Phase 8)."""

from __future__ import annotations

from codetrials.remediation.exploitability import ExploitabilityProof, build_proof
from codetrials.remediation.model import Finding


def verify_secret_finding(finding: Finding) -> ExploitabilityProof:
    return build_proof(
        finding, status="likely_exploitable", method="secret_confirmation",
        risk_summary="secret-like value detected (class/hash only)",
        limitations=("local pattern confirmation pending",),
    )
