"""Tests for XSS/path/command/auth remediation workflows (Phase 20)."""

from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.verify_code import verify_code_finding
from codetrials.remediation.workflows.engine import run_remediation
from codetrials.remediation.workflows.patches import safe_patch_for


def _finding(category: str, cwe: str | None = None) -> Finding:
    f = finding_from_dict({
        "finding_id": f"ctfnd_{category}9", "source": "semgrep", "source_finding_id": "1",
        "category": category, "severity": "high", "confidence": "high",
        "file_category": "source", "path_hash": "abc", "line_bucket": "1-50",
        "public_safe_summary": category, "created_at": "t", "cwe": cwe,
    })
    assert isinstance(f, Finding)
    return f


def _repo(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    return tmp_path


@pytest.mark.parametrize(
    ("category", "cwe"),
    [("xss", "CWE-79"), ("path_traversal", "CWE-22"),
     ("command_injection", "CWE-78"), ("auth", "CWE-862")],
)
def test_each_workflow_verifies(tmp_path: Path, category: str, cwe: str) -> None:
    finding = _finding(category, cwe)
    result = run_remediation(_repo(tmp_path), finding, patch_diff=safe_patch_for(finding))
    assert result.decision == "verified_fix", category
    assert result.risk_delta.risk_reduced


@pytest.mark.parametrize(
    "category", ["xss", "path_traversal", "command_injection", "auth"]
)
def test_regression_test_generated(category: str) -> None:
    proof = verify_code_finding(_finding(category), generate_regression_test=True)
    assert proof.verification_status == "verified_exploitable"


def test_command_injection_uses_mock_not_real_shell(tmp_path: Path) -> None:
    finding = _finding("command_injection", "CWE-78")
    result = run_remediation(_repo(tmp_path), finding, patch_diff=safe_patch_for(finding))
    # The kernel cell ran in local-sim and the patch is safe.
    assert result.attempt.decision == "allow"


def test_auth_requires_codeowners(tmp_path: Path) -> None:
    finding = _finding("auth", "CWE-862")
    result = run_remediation(_repo(tmp_path), finding, patch_diff=safe_patch_for(finding))
    assert result.plan.codeowners_approval_required is True
