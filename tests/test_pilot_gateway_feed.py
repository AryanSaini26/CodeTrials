from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.gateway_feed import build_gateway_feed, explain_gateway_feed
from codetrials.pilot.runtime_store import init_runtime_layout


def _git_init(path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    (path / "README.md").write_text("gateway feed\n", encoding="utf-8")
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
    tool: str = "repo",
    permission: str = "file_read",
    labels: list[str] | None = None,
    risk: str = "low",
    category: str = "mcp_tool_call",
    decision: str = "unknown",
) -> dict[str, object]:
    return {
        "event_id": event_id,
        "schema_version": "1.0",
        "event_category": category,
        "source_system": "mcp",
        "agent_identity_hash": "a" * 64,
        "session_hash": "b" * 64,
        "tool_category": tool,
        "permission_category": permission,
        "data_labels": labels or ["repo_internal"],
        "decision_category": decision,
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


def _calls(feed: dict[str, object]) -> list[dict[str, object]]:
    return cast(list[dict[str, object]], feed["calls"])


def test_gateway_feed_maps_safe_blocked_and_unknown_events(tmp_path: Path) -> None:
    source = tmp_path / "normalized-telemetry.json"
    _write_normalized(source, [
        _event("ctpilotevt_safe", tool="repo", permission="file_read", labels=["repo_internal"]),
        _event(
            "ctpilotevt_blocked",
            tool="network",
            permission="network_access",
            labels=["secret_like"],
            risk="high",
        ),
        _event(
            "ctpilotevt_unknown",
            tool="unknown",
            permission="not-a-real-permission",
            category="unknown",
            labels=["unknown_sensitive"],
        ),
    ])

    feed = build_gateway_feed(source, tmp_path / "gateway-pilot-feed.json")
    calls = _calls(feed)

    assert feed["call_count"] == 3
    assert calls[0]["gateway_call_category"] == "mcp_tool_call"
    assert calls[0]["decision"] == "gateway_allow"
    assert calls[0]["credential_scope_bucket"] == "file_read"
    assert calls[0]["data_labels"] == ["repo_internal"]
    assert calls[1]["decision"] == "gateway_dataflow_blocked"
    assert calls[1]["input_label"] == "secret_like"
    assert calls[2]["decision"] == "gateway_insufficient_context"
    assert calls[2]["permission_category"] == "unknown"
    assert "Gateway pilot feed" in explain_gateway_feed(feed)
    serialized = json.dumps(feed).lower()
    assert "raw_prompt" not in serialized
    assert "source_code" not in serialized
    assert "secret-value" not in serialized


def test_gateway_feed_cli_default_and_explain(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _git_init(tmp_path)
    latest = init_runtime_layout(tmp_path)
    _write_normalized(
        latest / "normalized-telemetry.json",
        [_event("ctpilotevt_cli", tool="network", permission="network_access")],
    )
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()

    result = runner.invoke(
        app,
        ["pilot", "feed", "gateway", "--out", "gateway-pilot-feed.json"],
    )
    assert result.exit_code == 0, result.output
    assert "Gateway pilot call" in result.output

    explain = runner.invoke(
        app,
        ["pilot", "feed", "gateway", "explain", "gateway-pilot-feed.json"],
    )
    assert explain.exit_code == 0, explain.output
    assert "mcp_tool_call" in explain.output
