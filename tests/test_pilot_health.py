# pyright: reportUnknownMemberType=false

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.event_store import store_events
from codetrials.pilot.health import build_health, health_json, render_readiness_summary
from codetrials.pilot.refresh import refresh_once
from codetrials.pilot.runtime_store import init_runtime_layout
from codetrials.pilot.telemetry_normalizer import normalize_event


def _git_init(path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    (path / "README.md").write_text("pilot health\n", encoding="utf-8")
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


def _normalized_document() -> dict[str, object]:
    event = normalize_event(
        "mcp",
        {
            "tool_category": "repo",
            "permission_category": "file_read",
            "input_label": "repo_internal",
            "decision_category": "allowed",
        },
        0,
    )
    return {
        "schema_version": "1.0",
        "event_count": 1,
        "source_counts": {"mcp": 1},
        "events": [event],
        "privacy": "source-free; categories, buckets, hashes, labels, decisions, and risk only",
    }


def _write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _make_ready(repo_root: Path) -> None:
    latest = init_runtime_layout(repo_root)
    normalized = latest / "normalized-telemetry.json"
    _write_json(normalized, _normalized_document())
    store_events(normalized, latest / "pilot-events.jsonl")
    refresh_once(repo_root, out=latest / "refresh-result.json")
    _write_json(
        latest / "pilot-proof.json",
        {
            "schema_version": "2.7",
            "kind": "pilot_proof",
            "state": "valid",
            "public_safe_summary": "fixture pilot proof valid",
        },
    )


def test_health_reports_not_ready_without_runtime(tmp_path: Path) -> None:
    report = build_health(tmp_path)

    assert report.state == "not_ready"
    assert report.blocking_issues
    assert "Blocking issues" in render_readiness_summary(report)
    assert json.loads(health_json(report))["state"] == "not_ready"


def test_health_reports_degraded_after_init(tmp_path: Path) -> None:
    init_runtime_layout(tmp_path)

    report = build_health(tmp_path)

    assert report.state == "degraded"
    assert not report.blocking_issues
    advisory_components = {issue.component for issue in report.advisory_issues}
    assert "telemetry normalized" in advisory_components
    assert "refresh complete" in advisory_components


def test_health_reports_ready_after_runtime_outputs(tmp_path: Path) -> None:
    _make_ready(tmp_path)

    report = build_health(tmp_path)

    assert report.state == "ready"
    assert not report.blocking_issues
    assert not report.advisory_issues
    checks = {check.name: check.state for check in report.checks}
    assert checks["event store verified"] == "pass"
    assert checks["ADR feed ready"] == "pass"
    assert checks["Trust feed ready"] == "pass"


def test_pilot_health_cli_json_and_readiness_summary(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _git_init(tmp_path)
    _make_ready(tmp_path)
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()

    health = runner.invoke(app, ["pilot", "health"])
    assert health.exit_code == 0, health.output
    assert "Production Pilot Runtime health" in health.output
    assert "state: ready" in health.output

    health_json_path = tmp_path / "pilot-health.json"
    health_json_result = runner.invoke(
        app,
        ["pilot", "health", "--format", "json", "--out", str(health_json_path)],
    )
    assert health_json_result.exit_code == 0, health_json_result.output
    payload = cast(dict[str, object], json.loads(health_json_path.read_text(encoding="utf-8")))
    assert payload["state"] == "ready"
    assert payload["blocking_count"] == 0

    summary_path = tmp_path / "pilot-readiness-summary.md"
    summary = runner.invoke(app, ["pilot", "readiness-summary", "--out", str(summary_path)])
    assert summary.exit_code == 0, summary.output
    text = summary_path.read_text(encoding="utf-8")
    assert "Blocking issues" in text
    assert "Advisory issues" in text
    assert "State: **ready**" in text
