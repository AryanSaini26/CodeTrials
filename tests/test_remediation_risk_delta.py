"""Tests for the risk delta engine (Phase 15)."""

from __future__ import annotations

from codetrials.remediation.exploitability import build_proof
from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.patch_verify import Gate, VerificationReport
from codetrials.remediation.risk_delta import compute_risk_delta, risk_delta_report_html


def _finding() -> Finding:
    f = finding_from_dict({
        "finding_id": "ctfnd_x", "source": "codeql", "source_finding_id": "1",
        "category": "sqli", "severity": "high", "confidence": "high",
        "file_category": "source", "path_hash": "abc", "line_bucket": "1-50",
        "public_safe_summary": "sqli", "created_at": "t", "cwe": "CWE-89",
    })
    assert isinstance(f, Finding)
    return f


def _verification(decision: str) -> VerificationReport:
    return VerificationReport(
        finding_id="ctfnd_x", attempt_id="ctatt_x", decision=decision,
        gates=(Gate("exploit_regression", decision == "verified_fix", None),),
        reason_codes=(), created_at="t",
    )


def _exploit() -> object:
    return build_proof(_finding(), status="verified_exploitable", method="regression_test")


def test_risk_reduced_on_verified_fix() -> None:
    delta = compute_risk_delta(_finding(), _exploit(), _verification("verified_fix"))  # type: ignore[arg-type]
    assert delta.risk_reduced is True
    assert delta.after["scanner_status"] == "removed"
    assert delta.confidence == "high"


def test_risk_unchanged_on_not_fixed() -> None:
    delta = compute_risk_delta(_finding(), _exploit(), _verification("not_fixed"))  # type: ignore[arg-type]
    assert delta.risk_reduced is False
    assert delta.after["scanner_status"] == "unchanged"


def test_requires_approval_unknown() -> None:
    delta = compute_risk_delta(_finding(), _exploit(), _verification("requires_approval"))  # type: ignore[arg-type]
    assert delta.risk_reduced is False
    assert delta.after["risk_score_bucket"] == "unknown"


def test_unknown_without_verification() -> None:
    delta = compute_risk_delta(_finding(), _exploit(), None)  # type: ignore[arg-type]
    assert delta.after["scanner_status"] == "unknown"
    assert delta.limitations


def test_report_html() -> None:
    delta = compute_risk_delta(_finding(), _exploit(), _verification("verified_fix"))  # type: ignore[arg-type]
    assert "risk delta" in risk_delta_report_html(delta)
