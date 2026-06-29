"""Tests for the verified PR workflow (Phase 21)."""

from __future__ import annotations

from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.patch_verify import Gate, VerificationReport
from codetrials.remediation.pr import (
    branch_name,
    comment_is_public_safe,
    render_check,
    render_comment,
)
from codetrials.remediation.risk_delta import compute_risk_delta


def _finding(category: str = "sqli") -> Finding:
    f = finding_from_dict({
        "finding_id": "ctfnd_abcd1234", "source": "codeql", "source_finding_id": "1",
        "category": category, "severity": "high", "confidence": "high",
        "file_category": "source", "path_hash": "abc", "line_bucket": "1-50",
        "public_safe_summary": "sqli", "created_at": "t", "cwe": "CWE-89",
    })
    assert isinstance(f, Finding)
    return f


def _verification(decision: str = "verified_fix") -> VerificationReport:
    return VerificationReport(
        finding_id="ctfnd_abcd1234", attempt_id="ctatt_x", decision=decision,
        gates=(Gate("exploit_regression", decision == "verified_fix", None),),
        reason_codes=() if decision == "verified_fix" else ("PATCH_DOES_NOT_FIX_FINDING",),
        created_at="t",
    )


def _delta(verification: VerificationReport) -> object:
    return compute_risk_delta(_finding(), None, verification)


def test_branch_name() -> None:
    assert branch_name(_finding()) == "codetrials/remediate-sqli-abcd1234"


def test_comment_snapshot_verified() -> None:
    verification = _verification("verified_fix")
    comment = render_comment(_finding(), verification, _delta(verification))  # type: ignore[arg-type]
    assert "<!-- codetrials-remediation-comment:v1 -->" in comment
    assert "**Decision:** VERIFIED FIX" in comment
    assert "SQL Injection" in comment
    assert "codetrials remediate proof verify" in comment


def test_comment_blocked_shows_reasons() -> None:
    verification = _verification("blocked_unsafe_patch")
    comment = render_comment(_finding(), verification, _delta(verification))  # type: ignore[arg-type]
    assert "Blocked for:" in comment


def test_check_payload_snapshot() -> None:
    check = render_check(_finding(), _verification("verified_fix"))
    assert check["conclusion"] == "success"
    assert check["name"] == "codetrials/verified-remediation"
    failed = render_check(_finding(), _verification("blocked_unsafe_patch"))
    assert failed["conclusion"] == "failure"


def test_comment_excludes_forbidden_data() -> None:
    verification = _verification("verified_fix")
    comment = render_comment(_finding(), verification, _delta(verification))  # type: ignore[arg-type]
    assert comment_is_public_safe(comment)
    for forbidden in ("/home/", ".py", "SELECT", "AKIA", "password="):
        assert forbidden not in comment


def test_check_excludes_forbidden_data() -> None:
    check = render_check(_finding(), _verification())
    blob = str(check)
    assert "/home/" not in blob
    assert "SELECT" not in blob
