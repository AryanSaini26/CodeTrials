# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit qualification scoring tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.intake import LaunchIntake, create_intake, write_intake
from codetrials.launch.qualification import (
    explain_qualification_score,
    load_qualification_score,
    qualification_report_html,
    score_intake,
    write_qualification_score,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def _qualified_intake() -> LaunchIntake:
    return create_intake("appsec").model_copy(
        update={
            "github_usage": "active",
            "mcp_usage": "active",
            "ci_usage": "active",
            "secrets_access": "limited",
            "production_access": "limited",
            "agent_pr_usage": "active",
            "agent_command_usage": "active",
            "agent_tool_usage": "active",
            "governance_owner": "ai_governance",
            "pilot_blockers": ["urgent"],
        }
    )


def _maybe_intake() -> LaunchIntake:
    return create_intake("platform-lead").model_copy(
        update={
            "github_usage": "experimental",
            "ci_usage": "experimental",
            "agent_pr_usage": "experimental",
            "secrets_access": "none",
            "production_access": "none",
            "pilot_blockers": ["security_review_required"],
        }
    )


def _unqualified_intake() -> LaunchIntake:
    return create_intake("startup_cto").model_copy(
        update={
            "github_usage": "none",
            "mcp_usage": "none",
            "ci_usage": "none",
            "secrets_access": "none",
            "production_access": "none",
            "agent_pr_usage": "none",
            "agent_command_usage": "none",
            "agent_tool_usage": "none",
            "pilot_blockers": ["no_sponsor", "no_agent_usage"],
        }
    )


def test_launch_qualification_outcomes_and_explanation() -> None:
    qualified = score_intake(_qualified_intake())
    maybe = score_intake(_maybe_intake())
    unqualified = score_intake(_unqualified_intake())
    needs_discovery = score_intake(create_intake("appsec"))

    assert qualified.outcome == "qualified"
    assert maybe.outcome == "maybe"
    assert unqualified.outcome == "unqualified"
    assert needs_discovery.outcome == "needs_discovery"
    assert qualified.confidence in ("medium", "high")
    assert "fake precision" in explain_qualification_score(qualified)
    assert "CodeTrials Launch Intake Report" in qualification_report_html(qualified)


def test_launch_qualification_write_and_load(tmp_path: Path) -> None:
    score = score_intake(_qualified_intake())
    path = write_qualification_score(tmp_path / "qualification-score.json", score)

    assert load_qualification_score(path) == score

    bad = tmp_path / "bad.json"
    bad.write_text("{", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid qualification score json"):
        load_qualification_score(bad)
    with pytest.raises(ValueError, match="not found"):
        load_qualification_score(tmp_path / "missing.json")


def test_launch_qualification_cli_score_explain_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    write_intake(root / "intake.json", _qualified_intake())

    score_result = runner.invoke(
        app,
        [
            "launch",
            "intake",
            "score",
            "--intake",
            "intake.json",
            "--out",
            "qualification-score.json",
        ],
    )
    assert score_result.exit_code == 0, score_result.output
    payload = json.loads((root / "qualification-score.json").read_text(encoding="utf-8"))
    assert payload["outcome"] == "qualified"

    explain_result = runner.invoke(
        app,
        ["launch", "intake", "score", "explain", "qualification-score.json"],
    )
    assert explain_result.exit_code == 0, explain_result.output
    assert "Qualification Score Explanation" in explain_result.output

    report_result = runner.invoke(
        app,
        ["launch", "intake", "report", "--out", "intake-report.html"],
    )
    assert report_result.exit_code == 0, report_result.output
    assert "Launch Intake Report" in (root / "intake-report.html").read_text(encoding="utf-8")


def test_launch_qualification_cli_requires_intake(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    result = runner.invoke(app, ["launch", "intake", "score"])

    assert result.exit_code == 2
    assert "Missing --intake" in result.output
