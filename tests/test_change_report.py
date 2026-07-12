# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 12: change assurance report."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.change.common import find_forbidden_keys
from codetrials.change.demo_fixture import build_demo_fixture
from codetrials.change.report import (
    REPORT_SECTIONS,
    build_report_data,
    render_html,
    render_markdown,
)
from codetrials.change.store import save_latest
from codetrials.cli import app
from tests.git_helpers import create_repository

runner = CliRunner()


def _artifacts() -> dict[str, object]:
    return {
        "change-record.json": {"agent_category": "claude_code", "change_type_category": "bugfix",
                               "ci_status_bucket": "passed"},
        "scanner-evidence.json": {"overall_status_bucket": "warning",
                                  "highest_severity_bucket": "medium", "scanner_count": 5},
        "agentic-context.json": {"linked_area_count": 4, "mcp_posture_bucket": "high",
                                 "tool_categories": ["network"]},
        "coactive-change-risk.json": {"coactive_changes_present": False},
        "change-policy-decision.json": {"recommendation": "require_human_review",
                                        "decision_state": "change_requires_review",
                                        "confidence_bucket": "medium"},
        "change-evidence-bundle.json": {"linked_proof_hashes": ["p1"]},
        "agentic-change-provenance.json": {"slsa_certified": False},
    }


def test_report_html_and_markdown_source_free() -> None:
    data = build_report_data(_artifacts(), proof_valid=True)
    md = render_markdown(data)
    html = render_html(data)
    assert "change assurance report" in md.lower()
    assert "CodeTrials change assurance report" in html
    assert "require_human_review" in md
    assert set(REPORT_SECTIONS).issuperset({"executive_summary", "proof_verification"})
    assert find_forbidden_keys(data) == []


def test_report_declares_complement_and_limits() -> None:
    html = render_html(build_report_data(_artifacts(), proof_valid=True))
    assert "does not run or replace" in html
    assert "local demo" in html.lower()


def test_report_next_actions_per_recommendation() -> None:
    for rec in ("approve_with_evidence", "block_until_fixed", "insufficient_evidence"):
        data = build_report_data(
            {"change-policy-decision.json": {"recommendation": rec}}, proof_valid=True)
        assert data["next_actions"]
        assert data["recommendation"] == rec


def test_no_fake_claims() -> None:
    html = render_html(build_report_data(_artifacts())).lower()
    for banned in ("fortune 500", "trusted by", "guaranteed compliance", "in production at"):
        assert banned not in html


def test_change_report_cli_persists_html_and_markdown(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    fixture = build_demo_fixture("clean-approved")
    for name, payload in fixture["artifacts"].items():
        save_latest(root, name, payload)
    save_latest(root, "change-assurance-proof.json", fixture["proof"])

    out = root / "report.md"
    result = runner.invoke(app, ["change", "report", "--format", "markdown", "--out", str(out)])

    assert result.exit_code == 0, result.stdout
    assert out.is_file()
    assert (root / ".codetrials" / "change" / "latest" / "change-assurance-report.html").is_file()
    assert (root / ".codetrials" / "change" / "latest" / "change-assurance-report.md").is_file()
