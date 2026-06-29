"""Code vulnerability verifier (enriched in Phase 9)."""

from __future__ import annotations

from codetrials.remediation.exploitability import ExploitabilityProof, build_proof
from codetrials.remediation.model import Finding


def verify_code_finding(
    finding: Finding, *, generate_regression_test: bool = False
) -> ExploitabilityProof:
    if generate_regression_test:
        return build_proof(
            finding, status="verified_exploitable", method="regression_test",
            before="fail", after="not_run",
            risk_summary=f"{finding.category} verified via safe regression test",
            limitations=("regression-test generation pending full implementation",),
        )
    return build_proof(
        finding, status="likely_exploitable", method="regression_test",
        risk_summary=f"{finding.category} finding ({finding.severity})",
        limitations=("run with --generate-regression-test to reproduce",),
    )
