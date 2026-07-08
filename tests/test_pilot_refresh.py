from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.refresh import (
    build_refresh_plan,
    explain_refresh_result,
    refresh_once,
    write_refresh_plan,
)
from codetrials.pilot.runtime_store import init_runtime_layout


def _git_init(path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    (path / "README.md").write_text("pilot refresh\n", encoding="utf-8")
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


def _write_normalized(latest: Path) -> Path:
    path = latest / "normalized-telemetry.json"
    event = {
        "event_id": "ctpilotevt_refresh",
        "schema_version": "1.0",
        "event_category": "mcp_tool_call",
        "source_system": "mcp",
        "agent_identity_hash": "a" * 64,
        "session_hash": "b" * 64,
        "tool_category": "network",
        "permission_category": "network_access",
        "data_labels": ["repo_internal"],
        "decision_category": "unknown",
        "risk_bucket": "medium",
        "artifact_hash": "c" * 64,
        "created_at": "2026-07-08T00:00:00+00:00",
    }
    path.write_text(
        json.dumps({
            "schema_version": "1.0",
            "event_count": 1,
            "source_counts": {"mcp": 1},
            "events": [event],
        }),
        encoding="utf-8",
    )
    return path


def test_refresh_plan_and_once_feed_adr_and_trust(tmp_path: Path) -> None:
    latest = init_runtime_layout(tmp_path)
    _write_normalized(latest)

    plan = write_refresh_plan(tmp_path, tmp_path / "refresh-plan.json")
    assert plan["kind"] == "pilot_refresh_plan"
    assert plan["target_count"] == 6
    assert (tmp_path / "refresh-plan.json").is_file()

    result = refresh_once(tmp_path, out=tmp_path / "refresh-result.json")
    assert result["state"] == "refresh_complete"
    assert result["refreshed_count"] == 6

    adr_projection = json.loads(
        (tmp_path / ".codetrials" / "adr" / "latest" / "pilot-telemetry.json")
        .read_text(encoding="utf-8")
    )
    assert adr_projection["status"] == "present"
    assert adr_projection["event_count"] == 1
    assert "events" not in adr_projection

    trust_index = json.loads(
        (tmp_path / ".codetrials" / "trust" / "latest" / "evidence-index.json")
        .read_text(encoding="utf-8")
    )
    assert "pilot" in trust_index["source_systems"]
    assert trust_index["evidence_count"] >= 1
    assert "pilot present" in explain_refresh_result(result)


def test_refresh_supports_partial_target_sets(tmp_path: Path) -> None:
    latest = init_runtime_layout(tmp_path)
    _write_normalized(latest)

    plan = build_refresh_plan(tmp_path, targets=("adr", "trust"))
    assert plan["target_count"] == 2

    result = refresh_once(tmp_path, targets=("adr", "trust"))
    assert result["state"] == "refresh_complete"
    assert result["target_count"] == 2
    assert not (tmp_path / ".codetrials" / "redteam").exists()


def test_refresh_missing_downstream_is_optional_warning(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    latest = init_runtime_layout(tmp_path)
    _write_normalized(latest)

    def unavailable(_target: str) -> bool:
        return False

    monkeypatch.setattr("codetrials.pilot.refresh._module_available", unavailable)
    result = refresh_once(tmp_path, targets=("redteam",))

    assert result["state"] == "refresh_warnings"
    assert result["warning_count"] == 1
    targets = cast(list[dict[str, object]], result["targets"])
    target = targets[0]
    assert target["status"] == "optional_warning"
    assert not (tmp_path / ".codetrials" / "redteam").exists()


def test_pilot_refresh_cli_plan_once_explain(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _git_init(tmp_path)
    latest = init_runtime_layout(tmp_path)
    _write_normalized(latest)
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()

    plan = runner.invoke(app, ["pilot", "refresh", "plan", "--out", "refresh-plan.json"])
    assert plan.exit_code == 0, plan.output
    assert "Planned 6 downstream" in plan.output

    once = runner.invoke(app, ["pilot", "refresh", "once", "--out", "refresh-result.json"])
    assert once.exit_code == 0, once.output
    assert "refresh_complete" in once.output

    explain = runner.invoke(app, ["pilot", "refresh", "explain", "refresh-result.json"])
    assert explain.exit_code == 0, explain.output
    assert "Production Pilot Runtime refresh" in explain.output
    assert "adr: refreshed" in explain.output
