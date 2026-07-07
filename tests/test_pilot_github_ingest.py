from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.github_ingest import (
    SUPPORTED_EVENTS,
    ingest_webhook_fixture,
    normalize_events,
    render_report,
)

FORBIDDEN_OUTPUT = (
    "alice@example.com",
    "Jane Doe",
    "src/private.py",
    "raw body",
    "Fix payment bug",
)


def _fixture(path: Path, event: str, *, agent: bool = False) -> Path:
    payload = {
        "event": event,
        "action": (
            "completed" if event in {"check_run", "check_suite", "workflow_run"} else "opened"
        ),
        "delivery_id": f"delivery-{event}",
        "payload": {
            "sender": {
                "login": "codex-agent[bot]" if agent else "jane",
                "name": "Jane Doe",
                "email": "alice@example.com",
                "type": "Bot" if agent else "User",
            },
            "repository": {
                "id": 99,
                "full_name": "private/customer-repo",
            },
            "pull_request": {
                "title": "Fix payment bug",
                "body": "raw body",
                "changed_files": ["src/private.py"],
            },
        },
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def _assert_public_safe(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    for forbidden in FORBIDDEN_OUTPUT:
        assert forbidden not in text


def test_github_webhook_ingests_and_normalizes_every_supported_event(tmp_path: Path) -> None:
    store_path = tmp_path / "github-webhook-events.json"

    for index, event in enumerate(SUPPORTED_EVENTS):
        fixture = _fixture(tmp_path / f"{event}.json", event, agent=index == 0)
        ingest_webhook_fixture(fixture, store_path)

    store = cast("dict[str, object]", json.loads(store_path.read_text(encoding="utf-8")))
    events = cast("list[dict[str, object]]", store["events"])
    assert store["event_count"] == len(SUPPORTED_EVENTS)
    assert {str(item["event"]) for item in events} == set(SUPPORTED_EVENTS)
    assert any(item["agent_like"] is True for item in events)
    _assert_public_safe(store_path)

    normalized_path = tmp_path / "github-normalized.json"
    normalized = normalize_events(store_path, normalized_path)
    assert normalized["event_count"] == len(SUPPORTED_EVENTS)
    assert normalized["agent_like_count"] == 1
    _assert_public_safe(normalized_path)

    report_path = tmp_path / "pilot-github-events.html"
    html = render_report(normalized_path, report_path)
    assert "Production Pilot GitHub Events" in html
    _assert_public_safe(report_path)


def test_github_webhook_rejects_unknown_event(tmp_path: Path) -> None:
    store_path = tmp_path / "events.json"
    unknown = _fixture(tmp_path / "unknown.json", "unknown")

    with pytest.raises(ValueError, match="unsupported"):
        ingest_webhook_fixture(unknown, store_path)


def test_pilot_github_cli_ingest_normalize_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runner = CliRunner()
    fixture_root = Path(__file__).parents[1] / "fixtures" / "pilot" / "github"
    monkeypatch.chdir(tmp_path)

    for name in ("pr-opened-agent.json", "check-run-completed.json"):
        result = runner.invoke(
            app,
            [
                "pilot",
                "github",
                "ingest-webhook-fixture",
                "--from",
                str(fixture_root / name),
                "--out",
                "github-webhook-events.json",
            ],
        )
        assert result.exit_code == 0, result.output

    normalize = runner.invoke(
        app,
        ["pilot", "github", "normalize", "--out", "github-normalized.json"],
    )
    assert normalize.exit_code == 0, normalize.output
    report = runner.invoke(app, ["pilot", "github", "report", "--out", "pilot-github-events.html"])
    assert report.exit_code == 0, report.output
    assert (tmp_path / "pilot-github-events.html").is_file()
    _assert_public_safe(tmp_path / "github-webhook-events.json")
    _assert_public_safe(tmp_path / "github-normalized.json")
    _assert_public_safe(tmp_path / "pilot-github-events.html")
