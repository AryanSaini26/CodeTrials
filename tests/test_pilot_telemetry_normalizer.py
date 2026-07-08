from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.telemetry_normalizer import (
    NORMALIZED_SCHEMA_VERSION,
    explain_normalized,
    load_normalized,
    normalize_event,
    normalize_sources,
    validate_normalized,
)

FORBIDDEN_OUTPUT = (
    "Fix the private customer bug",
    "src/private/customer.py",
    "jane@example.com",
    "https://example.invalid",
)


def _write_source(path: Path, events: list[dict[str, object]]) -> None:
    path.write_text(json.dumps({"schema_version": "2.7", "events": events}), encoding="utf-8")


def _assert_public_safe(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    for forbidden in FORBIDDEN_OUTPUT:
        assert forbidden not in text


def test_telemetry_normalizes_github_mcp_ci_agent_and_unknown(tmp_path: Path) -> None:
    github = tmp_path / "github-normalized.json"
    mcp = tmp_path / "mcp-normalized.json"
    ci = tmp_path / "ci-normalized.json"
    agent = tmp_path / "agent-normalized.json"
    unknown = tmp_path / "unknown-normalized.json"
    out = tmp_path / "normalized-telemetry.json"

    _write_source(github, [{"event": "pull_request", "agent_like": True, "actor_bucket": "agent"}])
    _write_source(
        mcp,
        [
            {
                "event_type": "mcp_tool_call",
                "tool_category": "network",
                "permission_category": "network_access",
                "input_label": "repo_internal",
            }
        ],
    )
    _write_source(ci, [{"event_type": "check_run", "status": "failure", "workflow_bucket": "ci"}])
    _write_source(agent, [{"agent_category": "codex", "outcome": "success"}])
    _write_source(unknown, [{"surprise": "field", "raw_prompt": "Fix the private customer bug"}])

    document = normalize_sources(
        {
            "github": github,
            "mcp": mcp,
            "ci": ci,
            "agent": agent,
            "unknown": unknown,
        },
        out,
    )
    events = cast(list[dict[str, object]], document["events"])

    assert document["event_count"] == 5
    assert {event["source_system"] for event in events} == {
        "github",
        "mcp",
        "ci",
        "agent",
        "unknown",
    }
    assert {event["event_category"] for event in events} >= {
        "github_event",
        "mcp_tool_call",
        "ci_event",
        "agent_session",
        "unknown",
    }
    assert validate_normalized(document) == []
    _assert_public_safe(out)


def test_normalized_event_schema_and_unknown_fields_are_conservative() -> None:
    event = normalize_event(
        "unknown",
        {
            "raw_prompt": "Fix the private customer bug",
            "path": "src/private/customer.py",
            "email": "jane@example.com",
        },
        0,
    )

    assert event["schema_version"] == NORMALIZED_SCHEMA_VERSION
    assert event["source_system"] == "unknown"
    assert event["event_category"] == "unknown"
    assert event["tool_category"] == "unknown"
    assert "raw_prompt" not in event
    assert "path" not in event
    assert "email" not in event


def test_normalized_telemetry_validation_reports_missing_fields() -> None:
    document: dict[str, object] = {
        "schema_version": NORMALIZED_SCHEMA_VERSION,
        "events": [{"event_id": "ctpilotevt_bad"}],
    }

    errors = validate_normalized(document)

    assert any("source_system is required" in error for error in errors)


def test_normalized_telemetry_explain_generates_summary(tmp_path: Path) -> None:
    source = tmp_path / "ci-normalized.json"
    out = tmp_path / "normalized-telemetry.json"
    _write_source(source, [{"event_type": "check_run", "status": "failure"}])
    document = normalize_sources({"ci": source}, out)

    explanation = explain_normalized(document)

    assert "1 event(s)" in explanation
    assert "Risk buckets" in explanation


def test_pilot_telemetry_cli_normalize_validate_explain(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = CliRunner()
    monkeypatch.chdir(tmp_path)
    _write_source(
        tmp_path / "mcp-normalized.json",
        [{"tool_category": "network", "permission_category": "network_access"}],
    )
    _write_source(tmp_path / "agent-normalized.json", [{"agent_category": "codex"}])

    normalize = runner.invoke(
        app,
        ["pilot", "telemetry", "normalize", "--out", "normalized-telemetry.json"],
    )
    assert normalize.exit_code == 0, normalize.output

    validate = runner.invoke(
        app,
        ["pilot", "telemetry", "validate", "normalized-telemetry.json"],
    )
    assert validate.exit_code == 0, validate.output

    explain = runner.invoke(
        app,
        ["pilot", "telemetry", "explain", "normalized-telemetry.json"],
    )
    assert explain.exit_code == 0, explain.output
    assert "Normalized telemetry" in explain.output
    assert load_normalized(tmp_path / "normalized-telemetry.json")["event_count"] == 2
