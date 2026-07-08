# pyright: reportUnknownMemberType=false

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.onboarding import (
    CHECKLIST_SECTIONS,
    onboarding_status,
    render_checklist,
    render_onboarding_plan,
)
from codetrials.pilot.runtime_store import init_runtime_layout


def _git_init(path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    (path / "README.md").write_text("pilot onboarding\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=path, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.email=t@t",
            "-c",
            "user.name=t",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-q",
            "-m",
            "init",
        ],
        cwd=path,
        check=True,
    )


def test_onboarding_plan_and_checklist_include_required_sections(tmp_path: Path) -> None:
    init_runtime_layout(tmp_path)

    plan = render_onboarding_plan(tmp_path, profile="github-mcp-ci")
    checklist = render_checklist(tmp_path)

    assert "Profile: `github-mcp-ci`" in plan
    for section in CHECKLIST_SECTIONS:
        assert f"**{section}**" in plan
        assert f"**{section}**" in checklist
    assert "GitHub webhooks, MCP observe/proxy telemetry" in plan
    assert "Status: **in_progress**" in checklist


def test_onboarding_status_tracks_runtime_progress(tmp_path: Path) -> None:
    before = onboarding_status(tmp_path)
    init_runtime_layout(tmp_path)
    after = onboarding_status(tmp_path)

    assert before["state"] == "needs_setup"
    assert cast(int, after["completed"]) > cast(int, before["completed"])
    assert after["next_section"] in CHECKLIST_SECTIONS


def test_pilot_onboard_cli_plan_checklist_status(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _git_init(tmp_path)
    init_runtime_layout(tmp_path)
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()

    plan_path = tmp_path / "pilot-onboarding-plan.md"
    plan = runner.invoke(
        app,
        ["pilot", "onboard", "--profile", "github-mcp-ci", "--out", str(plan_path)],
    )
    assert plan.exit_code == 0, plan.output
    assert plan_path.is_file()
    assert "Production Pilot Runtime onboarding plan" in plan_path.read_text(encoding="utf-8")

    checklist_path = tmp_path / "pilot-checklist.md"
    checklist = runner.invoke(
        app,
        ["pilot", "onboard", "checklist", "--out", str(checklist_path)],
    )
    assert checklist.exit_code == 0, checklist.output
    checklist_text = checklist_path.read_text(encoding="utf-8")
    assert "Production Pilot Runtime onboarding checklist" in checklist_text
    assert "security review package" in checklist_text

    status = runner.invoke(app, ["pilot", "onboard", "status"])
    assert status.exit_code == 0, status.output
    assert "Production Pilot Runtime onboarding" in status.output
    assert "state: in_progress" in status.output


def test_pilot_onboard_rejects_unknown_profile(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _git_init(tmp_path)
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()

    result = runner.invoke(app, ["pilot", "onboard", "--profile", "unknown"])

    assert result.exit_code == 2
    assert "unknown onboarding profile" in result.output
