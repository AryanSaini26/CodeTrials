from __future__ import annotations

from pathlib import Path

import pytest
from click import unstyle
from typer.testing import CliRunner

from codetrials.agents import (
    create_passport,
    explain_passport,
    route_agents,
    routing_report_json,
    verify_passport,
    write_passport,
)
from codetrials.cli import app
from tests.git_helpers import create_repository
from tests.test_trust import trust_history

runner = CliRunner()


def test_agent_passport_create_verify_and_explain(tmp_path: Path) -> None:
    passport = create_passport(
        identity="codex",
        version="1.2.3",
        capabilities=("bugfix", "tests"),
        trust_profile="trusted",
        cost_per_minute_usd=0.02,
    )
    path = tmp_path / "codex.passport.json"
    write_passport(passport, path)

    assert verify_passport(passport) == ()
    explanation = explain_passport(passport)
    assert "Identity: codex" in explanation
    assert "Capabilities: bugfix, tests" in explanation
    assert path.read_text(encoding="utf-8").endswith("\n")


def test_agent_passport_verify_reports_missing_capabilities() -> None:
    passport = create_passport(identity="unknown")

    assert verify_passport(passport) == ("at least one capability should be declared",)


def test_agent_router_recommends_trusted_agent_for_tag(tmp_path: Path) -> None:
    history = trust_history(tmp_path)

    recommendations = route_agents(history, "suite-trust", task_tag="bugfix")

    assert len(recommendations) == 1
    assert recommendations[0].task_tag == "bugfix"
    assert recommendations[0].agent_name == "good"
    assert recommendations[0].verdict == "trusted"
    assert "pass rate 100%" in recommendations[0].reason
    assert "good" in routing_report_json(recommendations)


def test_agent_passport_and_route_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    trust_history(root)
    monkeypatch.chdir(root)
    passport = root / "codex.passport.json"

    created = runner.invoke(
        app,
        [
            "agent",
            "passport",
            "create",
            "codex",
            "--version",
            "1.2.3",
            "--capability",
            "bugfix",
            "--trust-profile",
            "trusted",
            "--out",
            str(passport),
        ],
    )
    verified = runner.invoke(app, ["agent", "passport", "verify", str(passport)])
    explained = runner.invoke(app, ["agent", "passport", "explain", str(passport)])
    routed = runner.invoke(app, ["agent", "route", "latest", "--task-tag", "bugfix"])

    assert created.exit_code == 0
    assert verified.exit_code == 0
    assert explained.exit_code == 0
    assert "Identity: codex" in explained.stdout
    assert routed.exit_code == 0
    output = unstyle(routed.stdout)
    assert "Agent routing" in output
    assert "good" in output
    assert "trusted" in output
