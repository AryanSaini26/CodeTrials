from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.webhook import (
    load_state,
    start_receiver,
    stop_receiver,
    verify_signature_fixture,
)
from codetrials.risk import scan_and_redact

FIXTURE = Path("fixtures/pilot/github/signed-event.json")


def test_webhook_fixture_receiver_lifecycle(tmp_path: Path) -> None:
    state_path = tmp_path / "webhook-state.json"

    state = start_receiver(state_path)
    assert state.status == "running"
    assert state.mode == "fixture"
    assert state.external_calls is False
    assert load_state(state_path).status == "running"

    try:
        stop_receiver(state_path)
    except ValueError as error:
        assert "--confirm" in str(error)
    else:  # pragma: no cover - assertion clarity
        raise AssertionError("stop unexpectedly succeeded without confirm")

    stopped = stop_receiver(state_path, confirm=True)
    assert stopped.status == "stopped"
    assert load_state(state_path).status == "stopped"


def test_webhook_signature_fixture_verifies_without_persisting_secret() -> None:
    result = verify_signature_fixture(FIXTURE)

    assert result["valid"] is True
    assert result["event"] == "pull_request"
    assert result["secret_persisted"] is False
    assert result["body_persisted"] is False
    output = json.dumps(result, sort_keys=True)
    assert "codetrials-fixture-secret" not in output
    assert not scan_and_redact(output, "signature-check.json").matches


def test_webhook_cli_start_status_stop_and_verify(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture_path = Path(__file__).parents[1] / FIXTURE
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    state_path = tmp_path / "webhook-state.json"

    start = runner.invoke(
        app,
        ["pilot", "webhook", "start", "--mode", "fixture", "--out", str(state_path)],
    )
    assert start.exit_code == 0, start.output
    assert state_path.is_file()

    status = runner.invoke(app, ["pilot", "webhook", "status"])
    assert status.exit_code == 0, status.output
    assert "running" in status.output

    denied_stop = runner.invoke(app, ["pilot", "webhook", "stop"])
    assert denied_stop.exit_code == 2

    confirmed_stop = runner.invoke(app, ["pilot", "webhook", "stop", "--confirm"])
    assert confirmed_stop.exit_code == 0, confirmed_stop.output
    assert "stopped" in confirmed_stop.output

    out = tmp_path / "signature-check.json"
    verify = runner.invoke(
        app,
        [
            "pilot",
            "webhook",
            "verify-signature",
            "--from-fixture",
            str(fixture_path),
            "--out",
            str(out),
        ],
    )
    assert verify.exit_code == 0, verify.output
    payload = cast("dict[str, object]", json.loads(out.read_text(encoding="utf-8")))
    assert payload["valid"] is True
    assert "codetrials-fixture-secret" not in out.read_text(encoding="utf-8")
