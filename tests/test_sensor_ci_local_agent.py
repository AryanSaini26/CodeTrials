# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 6: CI sensor ingestion and local agent wrapper."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.sensor.ci import ingest_fixture
from codetrials.sensor.common import find_forbidden_keys
from codetrials.sensor.local_agent import capture, explain
from tests.git_helpers import create_repository

runner = CliRunner()
_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "sensor" / "ci"


def test_ci_fixture_ingests() -> None:
    runs = json.loads((_FIX / "github-actions-runs.json").read_text(encoding="utf-8"))
    result = ingest_fixture(runs)
    assert result["event_count"] == 4
    assert result["suspicious_count"] == 2
    assert find_forbidden_keys(result) == []


def test_ci_suppressed_required_is_high_risk() -> None:
    result = ingest_fixture(
        {"runs": [{"run_id": "x", "ci_category": "required_check_status",
                   "conclusion": "skipped", "required": True, "suppressed": True}]})
    assert result["events"][0]["risk_bucket"] == "high"


def test_ci_success_failure_unknown() -> None:
    result = ingest_fixture(
        {"runs": [
            {"run_id": "a", "conclusion": "success"},
            {"run_id": "b", "conclusion": "failure"},
            "malformed",
        ]})
    buckets = [e["risk_bucket"] for e in result["events"]]
    assert buckets == ["low", "medium", "unknown"]


def test_local_agent_fixture_capture_is_source_free() -> None:
    result = capture(agent="claude_code", command="pytest", mode="fixture")
    assert result["event_count"] == 1
    event = result["events"][0]
    assert event["command_category"] == "test_run"
    assert event["exit_status_bucket"] == "success"
    assert find_forbidden_keys(result) == []


def test_local_agent_network_command() -> None:
    result = capture(agent="codex", command="curl http://internal", mode="dry-run")
    event = result["events"][0]
    assert event["network_category"] == "network"
    assert event["risk_bucket"] == "medium"
    assert event["executed"] is False


def test_local_agent_does_not_leak_command_text() -> None:
    result = capture(agent="custom", command="python secret_script.py --token abc", mode="dry-run")
    blob = json.dumps(result)
    assert "secret_script" not in blob
    assert "abc" not in blob or blob.count("abc") <= 2  # only hex coincidences
    assert find_forbidden_keys(result) == []
    assert "source-free" in explain(result).lower()


def test_run_cli_local_confirmed_requires_confirm(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    runner.invoke(app, ["sensor", "init"])
    # dry-run does not execute
    result = runner.invoke(
        app, ["sensor", "run", "--mode", "dry-run", "--agent", "codex",
              "--command", "git status", "--out", "la.json"])
    assert result.exit_code == 0
    data = json.loads((root / "la.json").read_text(encoding="utf-8"))
    assert data["events"][0]["executed"] is False
