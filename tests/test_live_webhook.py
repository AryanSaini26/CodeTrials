# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""Batch 4: v3.4 live webhook verification, receiver scaffold, and fixture replay."""

from __future__ import annotations

import hmac
import json
from hashlib import sha256
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.live.webhook import (
    load_state,
    replay_fixture,
    start_receiver,
    stop_receiver,
    verify_files,
    verify_fixture,
)
from codetrials.risk import scan_and_redact
from tests.git_helpers import create_repository

FIXTURE = Path("fixtures/live/github/pull-request-opened.json")
SECRET = "codetrials-live-fixture-secret"

runner = CliRunner()


def _fixture_path() -> Path:
    return Path(__file__).parents[1] / FIXTURE


def _payload_text() -> str:
    return json.dumps(
        {
            "action": "opened",
            "changed_files": 2,
            "installation": {"id": 1001},
            "pull_request": {"id": 3003},
            "repository": {"id": 2002, "private": True},
            "sender": {"type": "Bot"},
        },
        sort_keys=True,
        separators=(",", ":"),
    )


def _signature(body: str, secret: str = SECRET) -> str:
    return "sha256=" + hmac.new(secret.encode(), body.encode(), sha256).hexdigest()


def test_live_webhook_fixture_verifies_deduplicates_and_remains_source_free(
    tmp_path: Path,
) -> None:
    dedup = tmp_path / "delivery-dedup.json"

    first = verify_fixture(_fixture_path(), dedup_state_path=dedup)
    second = verify_fixture(_fixture_path(), dedup_state_path=dedup)

    assert first["signature_status"] == "valid"
    assert first["state"] == "webhook_verified"
    assert first["dedup_status"] == "new"
    assert second["dedup_status"] == "duplicate"
    output = json.dumps(first, sort_keys=True)
    assert SECRET not in output
    assert _payload_text() not in output
    assert not scan_and_redact(output, "webhook-verification.json").matches


def test_live_webhook_fixture_rejects_invalid_and_missing_signature(tmp_path: Path) -> None:
    raw = cast("dict[str, object]", json.loads(_fixture_path().read_text(encoding="utf-8")))
    invalid = tmp_path / "invalid.json"
    raw["signature"] = "sha256=deadbeef"
    raw["headers"] = {
        "X-GitHub-Event": "pull_request",
        "X-GitHub-Delivery": "delivery-invalid",
        "X-Hub-Signature-256": "sha256=deadbeef",
    }
    invalid.write_text(json.dumps(raw), encoding="utf-8")

    result = verify_fixture(invalid)
    assert result["signature_status"] == "invalid"
    assert result["state"] == "webhook_invalid"
    reason_codes = cast("list[object]", result["reason_codes"])
    assert "LIVE_WEBHOOK_SIGNATURE_INVALID" in reason_codes

    missing = tmp_path / "missing.json"
    del raw["signature"]
    raw["headers"] = {"X-GitHub-Event": "pull_request", "X-GitHub-Delivery": "delivery-missing"}
    missing.write_text(json.dumps(raw), encoding="utf-8")
    missing_result = verify_fixture(missing)
    assert missing_result["signature_status"] == "missing"


def test_live_webhook_verify_files_uses_env_secret_without_printing_it(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    body = _payload_text()
    headers = {
        "X-GitHub-Event": "pull_request",
        "X-GitHub-Delivery": "delivery-files",
        "X-Hub-Signature-256": _signature(body),
    }
    headers_path = tmp_path / "headers.json"
    body_path = tmp_path / "body.json"
    headers_path.write_text(json.dumps(headers), encoding="utf-8")
    body_path.write_text(body, encoding="utf-8")
    monkeypatch.setenv("CODETRIALS_GITHUB_WEBHOOK_SECRET", SECRET)

    result = verify_files(headers_path=headers_path, body_path=body_path)

    assert result["signature_status"] == "valid"
    assert SECRET not in json.dumps(result)


def test_live_webhook_receiver_lifecycle_is_local_and_confirm_gated(tmp_path: Path) -> None:
    state_path = tmp_path / "webhook-state.json"

    state = start_receiver(state_path)
    assert state.status == "running"
    assert state.local_only is True
    assert state.external_calls is False
    assert load_state(state_path).endpoint.startswith("http://127.0.0.1:8765/")

    with pytest.raises(ValueError, match="--confirm"):
        stop_receiver(state_path)
    stopped = stop_receiver(state_path, confirm=True)
    assert stopped.status == "stopped"

    with pytest.raises(ValueError, match=r"127\.0\.0\.1"):
        start_receiver(tmp_path / "bad.json", host="0.0.0.0")


def test_live_webhook_replay_fixture_outputs_early_source_free_normalized_event() -> None:
    normalized = replay_fixture(_fixture_path())

    assert normalized["state"] == "webhook_normalized"
    assert normalized["event_category"] == "pull_request"
    assert normalized["action_category"] == "opened"
    assert normalized["sender_category"] == "bot"
    assert normalized["agent_signal_bucket"] == "bot_signal"
    assert normalized["changed_surface_bucket"] == "small"
    text = json.dumps(normalized, sort_keys=True)
    assert SECRET not in text
    assert "pull_request" in text
    assert _payload_text() not in text
    assert not scan_and_redact(text, "normalized-event.json").matches


def test_live_webhook_cli_verify_replay_and_receiver(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    fixture = _fixture_path()
    runner.invoke(app, ["live", "init"])

    verify_out = root / "webhook-verification.json"
    verify = runner.invoke(
        app,
        [
            "live",
            "webhook",
            "verify-fixture",
            "--from",
            str(fixture),
            "--out",
            str(verify_out),
        ],
    )
    replay_out = root / "normalized-event.json"
    replay = runner.invoke(
        app,
        [
            "live",
            "webhook",
            "replay-fixture",
            "--from",
            str(fixture),
            "--out",
            str(replay_out),
        ],
    )
    state_path = root / "webhook-state.json"
    serve = runner.invoke(
        app,
        [
            "live",
            "webhook",
            "serve",
            "--host",
            "127.0.0.1",
            "--port",
            "8765",
            "--out",
            str(state_path),
        ],
    )
    status = runner.invoke(app, ["live", "webhook", "status"])
    denied_stop = runner.invoke(app, ["live", "webhook", "stop"])
    confirmed_stop = runner.invoke(app, ["live", "webhook", "stop", "--confirm"])

    assert verify.exit_code == 0, verify.output
    assert replay.exit_code == 0, replay.output
    assert serve.exit_code == 0, serve.output
    assert status.exit_code == 0, status.output
    assert denied_stop.exit_code == 2
    assert confirmed_stop.exit_code == 0, confirmed_stop.output
    assert verify_out.is_file()
    assert replay_out.is_file()
    latest = root / ".codetrials" / "live" / "latest"
    assert (latest / "webhook-verification.json").is_file()
    assert (latest / "normalized-event.json").is_file()
    assert (latest / "webhook-state.json").is_file()
    assert SECRET not in (latest / "webhook-verification.json").read_text(encoding="utf-8")
