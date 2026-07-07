from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.mcp_events import ingest_fixture, normalize_events, privacy_check

FIXTURE = Path(__file__).parents[1] / "fixtures/pilot/mcp/tool-call-stream.json"


def test_mcp_event_ingest_normalize_and_privacy_check(tmp_path: Path) -> None:
    events_path = tmp_path / "mcp-events.json"
    normalized_path = tmp_path / "mcp-normalized.json"
    check_path = tmp_path / "mcp-privacy-check.json"

    store = ingest_fixture(FIXTURE, events_path)
    normalized = normalize_events(events_path, normalized_path)
    check = privacy_check(normalized_path, check_path)

    text = events_path.read_text(encoding="utf-8")
    assert store["event_count"] == 1
    assert normalized["tool_counts"] == {"github": 1}
    assert check["valid"] is True
    assert '"request"' not in text
    assert '"response"' not in text
    assert "fixture-request-hash" in text


def test_mcp_event_ingest_rejects_secret_like_raw_content(tmp_path: Path) -> None:
    fixture = tmp_path / "secret.json"
    fixture.write_text(
        json.dumps(
            {
                "events": [
                    {
                        "event_type": "mcp_tool_call",
                        "tool_category": "network",
                        "server_category": "remote",
                        "permission_category": "network_access",
                        "input_label": "repo_internal",
                        "output_label": "public",
                        "request": {"body": "API_KEY=super-secret-value"},
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="secret-like"):
        ingest_fixture(fixture, tmp_path / "out.json")


def test_mcp_event_ingest_rejects_malformed_events(tmp_path: Path) -> None:
    fixture = tmp_path / "malformed.json"
    fixture.write_text(json.dumps({"events": ["not-an-object"]}), encoding="utf-8")

    with pytest.raises(ValueError, match="malformed"):
        ingest_fixture(fixture, tmp_path / "out.json")


def test_mcp_event_ingest_buckets_unknown_categories(tmp_path: Path) -> None:
    fixture = tmp_path / "unknown.json"
    fixture.write_text(
        json.dumps(
            {
                "events": [
                    {
                        "event_type": "mcp_tool_call",
                        "tool_category": "llm-memory",
                        "server_category": "somewhere",
                        "permission_category": "everything",
                        "input_label": "mystery",
                        "output_label": "mystery",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    store = ingest_fixture(fixture, tmp_path / "out.json")
    event = cast(list[dict[str, object]], store["events"])[0]

    assert event["tool_category"] == "unknown"
    assert event["server_category"] == "unknown"
    assert event["permission_category"] == "unknown"
    assert event["input_label"] == "unknown_sensitive"
    assert event["output_label"] == "unknown_sensitive"


def test_mcp_event_cli_ingest_normalize_privacy_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = CliRunner()
    monkeypatch.chdir(tmp_path)
    events_path = tmp_path / "mcp-events.json"
    normalized_path = tmp_path / "mcp-normalized.json"
    check_path = tmp_path / "mcp-privacy-check.json"

    ingest = runner.invoke(
        app,
        [
            "pilot",
            "mcp",
            "ingest-fixture",
            "--from",
            str(FIXTURE),
            "--out",
            str(events_path),
        ],
    )
    assert ingest.exit_code == 0, ingest.output

    normalize = runner.invoke(
        app,
        ["pilot", "mcp", "normalize", "--out", str(normalized_path)],
    )
    assert normalize.exit_code == 0, normalize.output

    check = runner.invoke(
        app,
        ["pilot", "mcp", "privacy-check", str(normalized_path), "--out", str(check_path)],
    )
    assert check.exit_code == 0, check.output
    assert json.loads(check_path.read_text(encoding="utf-8"))["valid"] is True
