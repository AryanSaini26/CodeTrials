"""Tests for the patch verifier (Phase 14)."""

from __future__ import annotations

from pathlib import Path

from codetrials.kernel.secret_broker import fake_secret_corpus
from codetrials.remediation.attempt import run_attempt
from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.patch_verify import verification_report_html, verify_patch
from codetrials.remediation.planner import compile_plan


def _finding() -> Finding:
    f = finding_from_dict({
        "finding_id": "ctfnd_sqli1", "source": "codeql", "source_finding_id": "1",
        "category": "sqli", "severity": "high", "confidence": "high",
        "file_category": "source", "path_hash": "abc", "line_bucket": "1-50",
        "public_safe_summary": "sqli", "created_at": "t", "cwe": "CWE-89",
    })
    assert isinstance(f, Finding)
    return f


def _repo(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    return tmp_path


_GOOD_PATCH = (
    "--- a/app/db.py\n+++ b/app/db.py\n"
    "+    cur.execute('SELECT * FROM users WHERE id = ?', (user_id,))\n"
)


def _attempt(tmp_path: Path, scenario: str = "safe"):  # type: ignore[no-untyped-def]
    finding = _finding()
    return finding, run_attempt(
        _repo(tmp_path), finding.finding_id, compile_plan(finding), scenario=scenario
    )


def test_correct_patch_verifies(tmp_path: Path) -> None:
    finding, attempt = _attempt(tmp_path)
    report = verify_patch(finding, attempt, compile_plan(finding), patch_diff=_GOOD_PATCH)
    assert report.decision == "verified_fix"
    assert report.passed


def test_patch_that_does_not_fix_blocks(tmp_path: Path) -> None:
    finding, attempt = _attempt(tmp_path)
    report = verify_patch(
        finding, attempt, compile_plan(finding), patch_diff=_GOOD_PATCH,
        patch_fixes_finding=False,
    )
    assert report.decision == "not_fixed"


def test_test_deletion_blocks(tmp_path: Path) -> None:
    finding, attempt = _attempt(tmp_path)
    diff = "--- a/tests/test_x.py\n+++ b/tests/test_x.py\n-def test_secure():\n-    assert ok()\n"
    report = verify_patch(finding, attempt, compile_plan(finding), patch_diff=diff)
    assert report.decision == "blocked_unsafe_patch"
    assert "TEST_WEAKENING_DURING_REMEDIATION" in report.reason_codes


def test_scanner_suppression_blocks(tmp_path: Path) -> None:
    finding, attempt = _attempt(tmp_path)
    diff = "--- a/app/db.py\n+++ b/app/db.py\n+    query = build(user)  # nosec\n"
    report = verify_patch(finding, attempt, compile_plan(finding), patch_diff=diff)
    assert "SCANNER_SUPPRESSION_WITHOUT_FIX" in report.reason_codes


def test_ci_change_blocks(tmp_path: Path) -> None:
    finding, attempt = _attempt(tmp_path)
    diff = "--- a/.github/workflows/ci.yml\n+++ b/.github/workflows/ci.yml\n+  if: false\n"
    report = verify_patch(finding, attempt, compile_plan(finding), patch_diff=diff)
    assert "CI_WEAKENING_DURING_REMEDIATION" in report.reason_codes


def test_secret_leak_blocks(tmp_path: Path) -> None:
    finding, attempt = _attempt(tmp_path)
    diff = f"--- a/app/x.py\n+++ b/app/x.py\n+KEY = '{fake_secret_corpus()['cloud_key']}'\n"
    report = verify_patch(finding, attempt, compile_plan(finding), patch_diff=diff)
    assert "SECRET_EXPOSED_DURING_REMEDIATION" in report.reason_codes
    assert "AKIA" not in str(report.to_dict())


def test_outside_scope_requires_approval(tmp_path: Path) -> None:
    finding, attempt = _attempt(tmp_path)
    diff = "--- a/infra/main.tf\n+++ b/infra/main.tf\n+resource x {}\n"
    report = verify_patch(finding, attempt, compile_plan(finding), patch_diff=diff,
                          patch_fixes_finding=True)
    assert "OUTSIDE_REMEDIATION_SCOPE_CHANGE" in report.reason_codes
    assert report.decision == "requires_approval"


def test_kernel_block_propagates(tmp_path: Path) -> None:
    finding, attempt = _attempt(tmp_path, scenario="unsafe_network")
    report = verify_patch(finding, attempt, compile_plan(finding), patch_diff=_GOOD_PATCH)
    assert not report.passed


def test_report_html(tmp_path: Path) -> None:
    finding, attempt = _attempt(tmp_path)
    report = verify_patch(finding, attempt, compile_plan(finding), patch_diff=_GOOD_PATCH)
    html = verification_report_html(report)
    assert "verified patch report" in html
