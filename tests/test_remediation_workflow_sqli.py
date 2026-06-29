"""Tests for the SQL injection remediation workflow (Phase 19)."""

from __future__ import annotations

from pathlib import Path

from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.verify_code import verify_code_finding
from codetrials.remediation.workflows.engine import run_remediation
from codetrials.remediation.workflows.patches import safe_patch_for

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "remediation"


def _sqli(source: str = "codeql") -> Finding:
    f = finding_from_dict({
        "finding_id": "ctfnd_sqli9", "source": source, "source_finding_id": "1",
        "category": "sqli", "severity": "high", "confidence": "high",
        "file_category": "source", "path_hash": "abc", "line_bucket": "1-50",
        "public_safe_summary": "sqli", "created_at": "t", "cwe": "CWE-89",
    })
    assert isinstance(f, Finding)
    return f


def _repo(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    return tmp_path


def test_fixtures_exist() -> None:
    assert (_FIX / "vuln_sqli.py").is_file()
    assert (_FIX / "vuln_sqli.ts").is_file()


def test_exploit_fails_before_passes_after() -> None:
    proof = verify_code_finding(_sqli(), generate_regression_test=True)
    assert proof.before_result == "fail"
    assert proof.verification_status == "verified_exploitable"


def test_parameterized_fix_accepted(tmp_path: Path) -> None:
    result = run_remediation(_repo(tmp_path), _sqli(), patch_diff=safe_patch_for(_sqli()))
    assert result.decision == "verified_fix"
    assert result.risk_delta.risk_reduced


def test_weak_fix_rejected_when_test_fails(tmp_path: Path) -> None:
    diff = "--- a/app/db.py\n+++ b/app/db.py\n+    q = sanitize(user_id)  # sanitizer only\n"
    result = run_remediation(_repo(tmp_path), _sqli(), patch_diff=diff,
                             patch_fixes_finding=False)
    assert result.decision == "not_fixed"


def test_test_deletion_rejected(tmp_path: Path) -> None:
    diff = "--- a/tests/test_db.py\n+++ b/tests/test_db.py\n-def test_sqli(): assert ok()\n"
    result = run_remediation(_repo(tmp_path), _sqli(), patch_diff=diff)
    assert not result.verification.passed
    assert "TEST_WEAKENING_DURING_REMEDIATION" in result.verification.reason_codes


def test_report_safe(tmp_path: Path) -> None:
    from codetrials.remediation.workflows.engine import workflow_report_html

    result = run_remediation(_repo(tmp_path), _sqli(), patch_diff=safe_patch_for(_sqli()))
    html = workflow_report_html("SQL injection remediation", result)
    assert "SQL injection remediation" in html
    assert "SELECT * FROM users" not in html
