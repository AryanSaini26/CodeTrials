"""Tests for the dependency remediation workflow (Phase 17)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.workflows.engine import run_remediation, workflow_report_html
from codetrials.remediation.workflows.patches import safe_patch_for


def _dep_finding() -> Finding:
    f = finding_from_dict({
        "finding_id": "ctfnd_dep1", "source": "npm_audit", "source_finding_id": "lodash",
        "category": "dependency", "severity": "critical", "confidence": "high",
        "file_category": "dependency", "path_hash": "abc", "line_bucket": "unknown",
        "public_safe_summary": "vuln dep", "created_at": "t",
        "package": "lodash", "fixed_version": "4.17.21",
    })
    assert isinstance(f, Finding)
    return f


def _repo(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    (tmp_path / "package.json").write_text(json.dumps({"dependencies": {"lodash": "^4"}}),
                                           encoding="utf-8")
    return tmp_path


def test_safe_dependency_remediation_verifies(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    result = run_remediation(repo, _dep_finding(), scenario="safe",
                             patch_diff=safe_patch_for(_dep_finding()))
    assert result.decision == "verified_fix"
    assert result.risk_delta.risk_reduced


def test_unsafe_dependency_attempt_blocked(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    result = run_remediation(repo, _dep_finding(), scenario="unsafe_network")
    assert not result.verification.passed


def test_dangerous_dependency_patch_blocked(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    diff = '--- a/package.json\n+++ b/package.json\n+    "evil": "*"\n'
    result = run_remediation(repo, _dep_finding(), scenario="safe", patch_diff=diff)
    assert not result.verification.passed


def test_workflow_persists_and_reports(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    result = run_remediation(repo, _dep_finding(), patch_diff=safe_patch_for(_dep_finding()))
    saved = (repo / ".codetrials" / "remediation" / "ctfnd_dep1" / "workflow-result.json")
    assert saved.is_file()
    html = workflow_report_html("Dependency remediation", result)
    assert "Dependency remediation" in html


def test_report_excludes_raw_patch(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    result = run_remediation(repo, _dep_finding(), patch_diff=safe_patch_for(_dep_finding()))
    assert "package-lock.json" not in workflow_report_html("x", result)
