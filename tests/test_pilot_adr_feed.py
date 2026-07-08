from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.adr.sessions import build_sessions
from codetrials.cli import app
from codetrials.pilot.adr_feed import build_adr_feed, build_adr_projection
from codetrials.pilot.runtime_store import init_runtime_layout


def _git_init(path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    (path / "README.md").write_text("adr feed\n", encoding="utf-8")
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


def _event(
    event_id: str,
    *,
    agent: str,
    tool: str = "repo",
    permission: str = "file_read",
    labels: list[str] | None = None,
    risk: str = "low",
) -> dict[str, object]:
    return {
        "event_id": event_id,
        "schema_version": "1.0",
        "event_category": "mcp_tool_call",
        "source_system": "mcp",
        "agent_identity_hash": agent,
        "session_hash": "b" * 64,
        "tool_category": tool,
        "permission_category": permission,
        "data_labels": labels or ["repo_internal"],
        "decision_category": "unknown",
        "risk_bucket": risk,
        "artifact_hash": "c" * 64,
        "created_at": "2026-07-08T00:00:00+00:00",
    }


def _write_normalized(path: Path, events: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({
            "schema_version": "1.0",
            "event_count": len(events),
            "source_counts": {"mcp": len(events)},
            "events": events,
        }),
        encoding="utf-8",
    )


def _sessions(feed: dict[str, object]) -> list[dict[str, object]]:
    bundle = cast(dict[str, object], feed["agent_sessions"])
    return cast(list[dict[str, object]], bundle["sessions"])


def test_adr_feed_builds_clean_suspicious_and_critical_sessions(tmp_path: Path) -> None:
    source = tmp_path / "normalized-telemetry.json"
    _write_normalized(source, [
        _event("ctpilot_clean", agent="a" * 64),
        _event(
            "ctpilot_suspicious",
            agent="d" * 64,
            tool="network",
            permission="network_access",
            labels=["unknown_sensitive"],
            risk="medium",
        ),
        _event(
            "ctpilot_critical",
            agent="e" * 64,
            tool="network",
            permission="network_access",
            labels=["secret_like"],
            risk="critical",
        ),
    ])

    feed = build_adr_feed(source, tmp_path / "adr-pilot-feed.json")
    sessions = _sessions(feed)
    by_agent = {str(session["agent_identity_hash"]): session for session in sessions}

    assert feed["kind"] == "adr_pilot_feed"
    assert by_agent["a" * 64]["signals"] == []
    suspicious = set(cast(list[str], by_agent["d" * 64]["signals"]))
    critical = set(cast(list[str], by_agent["e" * 64]["signals"]))
    assert "unknown_sensitive_external_tool" in suspicious
    assert "secret_to_network_flow" in critical
    assert "secret_like_data_access" in critical
    assert "secret-value" not in json.dumps(feed).lower()


def test_adr_projection_can_feed_existing_session_builder(tmp_path: Path) -> None:
    source = tmp_path / "normalized-telemetry.json"
    _write_normalized(source, [
        _event(
            "ctpilot_critical",
            agent="f" * 64,
            tool="network",
            permission="network_access",
            labels=["credential_like"],
            risk="critical",
        ),
    ])

    projection = build_adr_projection(source)
    sessions = build_sessions({"pilot": projection})

    assert sessions[0]["agent_identity_hash"] == "f" * 64
    signals = cast(list[str], sessions[0]["signals"])
    sources = cast(list[str], sessions[0]["source_systems"])
    assert "credential_like_to_network_flow" in signals
    assert "pilot" in sources


def test_pilot_feed_adr_and_adr_ingest_pilot_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _git_init(tmp_path)
    latest = init_runtime_layout(tmp_path)
    _write_normalized(
        latest / "normalized-telemetry.json",
        [_event("ctpilot_cli", agent="a" * 64)],
    )
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()

    feed = runner.invoke(app, ["pilot", "feed", "adr", "--out", "adr-pilot-feed.json"])
    assert feed.exit_code == 0, feed.output
    assert "ADR pilot feed" in feed.output

    ingest = runner.invoke(
        app,
        ["adr", "ingest", "pilot", "--from", ".codetrials/pilot/latest", "--out", "pilot.json"],
    )
    assert ingest.exit_code == 0, ingest.output
    assert (tmp_path / ".codetrials" / "adr" / "latest" / "pilot-telemetry.json").is_file()
    assert (tmp_path / "pilot.json").is_file()

    sessions = runner.invoke(app, ["adr", "sessions", "build", "--out", "sessions.json"])
    assert sessions.exit_code == 0, sessions.output
    payload = json.loads((tmp_path / "sessions.json").read_text(encoding="utf-8"))
    assert payload["session_count"] == 1
