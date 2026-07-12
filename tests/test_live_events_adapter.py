# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""Batch 5: v3.4 live event normalization and v3.3 change-record adapter."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.change.common import find_forbidden_keys
from codetrials.change.record import validate_record
from codetrials.cli import app
from codetrials.live.change_adapter import change_record_from_event
from codetrials.live.events import normalize_payload
from codetrials.risk import scan_and_redact
from tests.git_helpers import create_repository

runner = CliRunner()


def _base_payload(**extra: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "action": "opened",
        "installation": {"id": 1001},
        "repository": {"id": 2002, "private": True},
        "pull_request": {"id": 3003},
        "sender": {"type": "Bot"},
        "changed_files": 2,
    }
    payload.update(extra)
    return payload


@pytest.mark.parametrize(
    ("event", "payload", "expected_ci", "expected_review", "expected_comment"),
    [
        ("pull_request", _base_payload(), "not_applicable", "not_applicable", "absent"),
        (
            "pull_request_review",
            _base_payload(action="submitted", review={"state": "approved"}),
            "not_applicable",
            "approved",
            "absent",
        ),
        (
            "check_suite",
            _base_payload(action="completed", conclusion="success"),
            "passed",
            "not_applicable",
            "absent",
        ),
        (
            "check_run",
            _base_payload(action="completed", conclusion="failure"),
            "failed",
            "not_applicable",
            "absent",
        ),
        (
            "workflow_run",
            _base_payload(action="completed", conclusion="success"),
            "passed",
            "not_applicable",
            "absent",
        ),
        (
            "push",
            _base_payload(action="created", pull_request={}),
            "not_applicable",
            "not_applicable",
            "absent",
        ),
        (
            "issue_comment",
            _base_payload(action="created", issue={"number": 42}),
            "not_applicable",
            "not_applicable",
            "present",
        ),
    ],
)
def test_live_event_normalizes_supported_events_source_free(
    event: str,
    payload: dict[str, object],
    expected_ci: str,
    expected_review: str,
    expected_comment: str,
) -> None:
    normalized = normalize_payload(payload, event=event, delivery_id=f"delivery-{event}")

    assert normalized["event_category"] == event
    assert normalized["state"] == "webhook_normalized"
    assert normalized["ci_status_bucket"] == expected_ci
    assert normalized["review_status_bucket"] == expected_review
    assert normalized["comment_presence_bucket"] == expected_comment
    assert normalized["delivery_hash"] != f"delivery-{event}"
    text = json.dumps(normalized, sort_keys=True)
    assert "1001" not in text
    assert "2002" not in text
    assert "3003" not in text
    assert find_forbidden_keys(normalized) == []
    assert not scan_and_redact(text, "normalized-event.json").matches


def test_live_event_unknown_is_warning_like_without_private_data() -> None:
    normalized = normalize_payload(
        _base_payload(action="added"),
        event="membership",
        delivery_id="delivery-unknown",
    )

    assert normalized["event_category"] == "unknown"
    assert normalized["state"] == "webhook_invalid"
    assert normalized["reason_codes"] == ["LIVE_WEBHOOK_EVENT_REJECTED"]
    assert find_forbidden_keys(normalized) == []


def test_live_event_rejects_malformed_fixture_and_raw_private_payload(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text("[]", encoding="utf-8")

    from codetrials.live.events import normalize_fixture

    with pytest.raises(ValueError, match="must be a JSON object"):
        normalize_fixture(bad)
    with pytest.raises(ValueError, match="raw private"):
        normalize_payload(
            _base_payload(pull_request={"id": 3003, "title": "raw private title"}),
            event="pull_request",
            delivery_id="delivery-private",
        )


def test_live_change_adapter_generates_valid_v3_3_record() -> None:
    normalized = normalize_payload(
        _base_payload(agent_authored=True),
        event="pull_request",
        delivery_id="delivery-adapter",
    )

    record = change_record_from_event(normalized)

    assert validate_record(record)["valid"] is True
    assert record["source_system_category"] == "github"
    assert record["author_category"] == "agent"
    assert record["touched_surface_bucket"] == "narrow"
    assert "source_event_hash" in record
    assert find_forbidden_keys(record) == []


def test_live_change_adapter_rejects_unknown_and_malformed_events() -> None:
    unknown = normalize_payload(
        _base_payload(),
        event="repository",
        delivery_id="delivery-repository",
    )
    with pytest.raises(ValueError, match="unknown live event"):
        change_record_from_event(unknown)
    with pytest.raises(ValueError, match="missing required"):
        change_record_from_event({"event_category": "pull_request"})


def test_live_change_record_cli_from_replayed_fixture(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    fixture = (
        Path(__file__).parents[1]
        / "fixtures"
        / "live"
        / "github"
        / "pull-request-opened.json"
    )
    runner.invoke(app, ["live", "init"])
    normalized_path = root / "normalized-event.json"
    replay = runner.invoke(
        app,
        [
            "live",
            "webhook",
            "replay-fixture",
            "--from",
            str(fixture),
            "--out",
            str(normalized_path),
        ],
    )
    record_path = root / "change-record.json"
    convert = runner.invoke(
        app,
        [
            "live",
            "change-record",
            "from-event",
            "--event",
            str(normalized_path),
            "--out",
            str(record_path),
        ],
    )

    assert replay.exit_code == 0, replay.output
    assert convert.exit_code == 0, convert.output
    record = json.loads(record_path.read_text(encoding="utf-8"))
    assert validate_record(record)["valid"] is True
    assert (root / ".codetrials" / "live" / "latest" / "change-record.json").is_file()
