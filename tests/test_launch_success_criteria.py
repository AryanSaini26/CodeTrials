# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit success criteria tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.success_criteria import (
    SUCCESS_PROFILE_ORDER,
    SuccessCriteriaDocument,
    SuccessCriterion,
    generate_success_criteria,
    load_success_criteria,
    success_criteria_report_html,
    summarize_success_criteria,
    write_success_criteria,
    write_success_criteria_report,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_launch_success_criteria_generate_measurable_for_all_profiles() -> None:
    for profile in SUCCESS_PROFILE_ORDER:
        document = generate_success_criteria(profile)
        summary = summarize_success_criteria(document)

        assert document.profile == profile
        assert document.criteria
        assert summary.outcome == "pending"
        assert summary.pending == len(document.criteria)
        assert "Source-free" in document.privacy_boundary
        for criterion in document.criteria:
            assert criterion.id
            assert criterion.description
            assert criterion.measurement
            assert criterion.status == "pending"
            assert criterion.evidence_summary == "Not evaluated yet."


def test_launch_success_criteria_github_mcp_ci_examples() -> None:
    document = generate_success_criteria("github-mcp-ci")
    descriptions = {criterion.description for criterion in document.criteria}

    assert "GitHub App or webhook fixture connected" in descriptions
    assert "MCP telemetry ingested source-free" in descriptions
    assert "CI telemetry ingested source-free" in descriptions
    assert "privacy policy enforced" in descriptions
    assert "console state generated" in descriptions
    assert "ADR report generated" in descriptions
    assert "Trust Center report generated" in descriptions
    assert "proofs verified" in descriptions
    assert "buyer identifies at least one useful finding or governance gap" in descriptions


def test_launch_success_criteria_summarizes_success_partial_failed() -> None:
    base = generate_success_criteria("assessment-lite")

    success = SuccessCriteriaDocument(
        version=base.version,
        profile=base.profile,
        privacy_boundary=base.privacy_boundary,
        criteria=tuple(
            SuccessCriterion(
                id=criterion.id,
                description=criterion.description,
                measurement=criterion.measurement,
                required=criterion.required,
                status="met",
                evidence_summary="Reviewed source-free artifact.",
            )
            for criterion in base.criteria
        ),
    )
    assert summarize_success_criteria(success).outcome == "success"

    partial = SuccessCriteriaDocument(
        version=base.version,
        profile=base.profile,
        privacy_boundary=base.privacy_boundary,
        criteria=(
            SuccessCriterion(
                id="one",
                description="one met",
                measurement="measured",
                status="met",
                evidence_summary="met",
            ),
            SuccessCriterion(
                id="two",
                description="two pending",
                measurement="measured",
                status="pending",
                evidence_summary="pending",
            ),
        ),
    )
    assert summarize_success_criteria(partial).outcome == "partial"

    failed = SuccessCriteriaDocument(
        version=base.version,
        profile=base.profile,
        privacy_boundary=base.privacy_boundary,
        criteria=(
            SuccessCriterion(
                id="required-fail",
                description="required failed",
                measurement="measured",
                status="failed",
                evidence_summary="not met",
            ),
        ),
    )
    summary = summarize_success_criteria(failed)
    assert summary.outcome == "failed"
    assert summary.required_failed == 1


def test_launch_success_criteria_write_load_report(tmp_path: Path) -> None:
    criteria_path = write_success_criteria(tmp_path / "success-criteria.json", "github-mcp-ci")
    loaded = load_success_criteria(criteria_path)
    report_path = write_success_criteria_report(tmp_path / "success-criteria.html", criteria_path)
    html = success_criteria_report_html(criteria_path)

    assert loaded.profile == "github-mcp-ci"
    assert summarize_success_criteria(loaded).outcome == "pending"
    assert "CodeTrials Pilot Success Criteria" in html
    assert "Outcome: <strong>pending</strong>" in report_path.read_text(encoding="utf-8")


def test_launch_success_criteria_rejects_invalid_inputs(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unknown success criteria profile"):
        generate_success_criteria("unknown")

    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"criteria": [{"id": "x", "status": "weird"}]}), encoding="utf-8")

    with pytest.raises(ValueError, match="unknown criterion status"):
        load_success_criteria(bad)


def test_launch_success_criteria_cli_generate_and_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    generated = runner.invoke(
        app,
        [
            "launch",
            "success-criteria",
            "generate",
            "--profile",
            "github-mcp-ci",
            "--out",
            "success-criteria.json",
        ],
    )
    assert generated.exit_code == 0, generated.output
    data = json.loads((root / "success-criteria.json").read_text(encoding="utf-8"))
    assert data["profile"] == "github-mcp-ci"

    report = runner.invoke(
        app,
        [
            "launch",
            "success-criteria",
            "report",
            "--criteria",
            "success-criteria.json",
            "--out",
            "success-criteria.html",
        ],
    )
    assert report.exit_code == 0, report.output
    assert "CodeTrials Pilot Success Criteria" in (root / "success-criteria.html").read_text(
        encoding="utf-8"
    )

    bad = runner.invoke(app, ["launch", "success-criteria", "generate", "--profile", "unknown"])
    assert bad.exit_code == 2
    assert "unknown success criteria profile" in bad.output
