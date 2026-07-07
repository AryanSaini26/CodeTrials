from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.agent_events import ingest_fixture, normalize_events, render_report

FIXTURE = Path(__file__).parents[1] / "fixtures/pilot/agents/session-events.json"
FORBIDDEN_OUTPUT = (
    "Fix the customer checkout validation bug",
    "Implemented the validation fix",
    "src/private/customer_file.py",
    "pytest tests/test_customer_flow.py",
    "2 passed",
)


def _assert_public_safe(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    for forbidden in FORBIDDEN_OUTPUT:
        assert forbidden not in text


def test_agent_session_fixture_ingests_normalizes_and_reports(tmp_path: Path) -> None:
    events_path = tmp_path / "agent-events.json"
    normalized_path = tmp_path / "agent-normalized.json"
    report_path = tmp_path / "pilot-agent-events.html"

    store = ingest_fixture(FIXTURE, events_path)
    normalized = normalize_events(events_path, normalized_path)
    html = render_report(normalized_path, report_path)

    assert store["event_count"] == 3
    assert normalized["unknown_agent_count"] == 1
    assert "Production Pilot Agent Sessions" in html
    _assert_public_safe(events_path)
    _assert_public_safe(normalized_path)
    _assert_public_safe(report_path)


def test_agent_session_known_and_unknown_categories(tmp_path: Path) -> None:
    store = ingest_fixture(FIXTURE, tmp_path / "agent-events.json")
    events = cast(list[dict[str, object]], store["events"])
    categories = {str(event["agent_category"]) for event in events}

    assert {"codex", "claude_code", "unknown"} <= categories
    assert any(event["outcome"] == "success" for event in events)
    assert all("prompt_hash" in event for event in events)
    assert all("completion_hash" in event for event in events)


def test_agent_session_rejects_malformed_sessions(tmp_path: Path) -> None:
    fixture = tmp_path / "bad.json"
    fixture.write_text(json.dumps({"sessions": ["not-an-object"]}), encoding="utf-8")

    with pytest.raises(ValueError, match="malformed"):
        ingest_fixture(fixture, tmp_path / "agent-events.json")


def test_agent_session_rejects_secret_like_content(tmp_path: Path) -> None:
    fixture = tmp_path / "secret.json"
    fixture.write_text(
        json.dumps(
            {
                "sessions": [
                    {
                        "agent": "codex",
                        "outcome": "success",
                        "prompt": "Use TOKEN=super-secret-value",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="secret-like"):
        ingest_fixture(fixture, tmp_path / "agent-events.json")


def test_pilot_agents_cli_ingest_normalize_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = CliRunner()
    monkeypatch.chdir(tmp_path)

    ingest = runner.invoke(
        app,
        [
            "pilot",
            "agents",
            "ingest-fixture",
            "--from",
            str(FIXTURE),
            "--out",
            "agent-events.json",
        ],
    )
    assert ingest.exit_code == 0, ingest.output

    normalize = runner.invoke(
        app,
        ["pilot", "agents", "normalize", "--out", "agent-normalized.json"],
    )
    assert normalize.exit_code == 0, normalize.output

    report = runner.invoke(
        app,
        ["pilot", "agents", "report", "--out", "pilot-agent-events.html"],
    )
    assert report.exit_code == 0, report.output
    _assert_public_safe(tmp_path / "agent-events.json")
    _assert_public_safe(tmp_path / "agent-normalized.json")
    _assert_public_safe(tmp_path / "pilot-agent-events.html")
