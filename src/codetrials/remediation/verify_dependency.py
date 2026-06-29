"""Dependency exploitability verifier (enriched in Phase 7)."""

from __future__ import annotations

from codetrials.remediation.exploitability import ExploitabilityProof, build_proof
from codetrials.remediation.model import Finding


def verify_dependency_finding(finding: Finding) -> ExploitabilityProof:
    status = "likely_exploitable" if finding.fixed_version else "not_reproduced"
    return build_proof(
        finding, status=status, method="version_check",
        risk_summary=f"dependency {finding.package or 'unknown'} ({finding.severity})",
        limitations=("local manifest/reachability checks pending",),
    )
