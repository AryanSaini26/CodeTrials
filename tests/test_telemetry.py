from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.telemetry import (
    ALLOWED_FIELDS,
    FORBIDDEN_FIELDS,
    TelemetryClient,
    TelemetryError,
    TelemetryEvent,
    assert_no_forbidden,
    duration_bucket,
    event_payload,
    sanitize_payload,
)


def test_disabled_by_default(tmp_path: Path) -> None:
    client = TelemetryClient(tmp_path)
    assert client.enabled is False


def test_enable_and_disable(tmp_path: Path) -> None:
    client = TelemetryClient(tmp_path)
    client.enable()
    assert client.enabled is True
    client.disable()
    assert client.enabled is False


def test_preview_only_contains_allowed_fields(tmp_path: Path) -> None:
    payload = TelemetryClient(tmp_path).preview()
    assert set(payload) <= ALLOWED_FIELDS
    assert not (set(payload) & FORBIDDEN_FIELDS)
    assert payload["event"] == "run_completed"
    assert str(payload["anonymous_install_id"]).startswith("anon-")


def test_sanitize_drops_unknown_fields() -> None:
    raw = {"event": "run_completed", "os": "linux", "weird_field": "x"}
    sanitized = sanitize_payload(raw)
    assert "weird_field" not in sanitized
    assert sanitized["os"] == "linux"


@pytest.mark.parametrize("forbidden", sorted(FORBIDDEN_FIELDS))
def test_forbidden_fields_are_rejected(forbidden: str) -> None:
    with pytest.raises(TelemetryError):
        assert_no_forbidden({forbidden: "sensitive value"})


def test_event_payload_rejects_unknown_event(tmp_path: Path) -> None:
    event = TelemetryEvent(
        event="not_a_real_event",
        anonymous_install_id="anon-1",
        codetrials_version="0",
        os="linux",
        python_version="3.12",
        command_name="x",
    )
    with pytest.raises(TelemetryError):
        event_payload(event)


def test_emit_no_op_when_disabled(tmp_path: Path) -> None:
    sent: list[dict[str, object]] = []
    client = TelemetryClient(tmp_path, sender=sent.append)
    event = client.build_event("init_completed", command_name="init")
    assert client.emit(event) is False
    assert sent == []


def test_emit_sends_sanitized_payload_when_enabled(tmp_path: Path) -> None:
    sent: list[dict[str, object]] = []
    client = TelemetryClient(tmp_path, sender=sent.append)
    client.enable()
    event = client.build_event("init_completed", command_name="init")
    assert client.emit(event) is True
    assert len(sent) == 1
    assert set(sent[0]) <= ALLOWED_FIELDS


def test_duration_bucketing_hides_exact_time() -> None:
    assert duration_bucket(0.2) == "<1s"
    assert duration_bucket(3) == "1-5s"
    assert duration_bucket(10) == "5-30s"
    assert duration_bucket(60) == "30s-2m"
    assert duration_bucket(300) == ">2m"


def test_install_id_is_stable(tmp_path: Path) -> None:
    client = TelemetryClient(tmp_path)
    first = client.install_id()
    assert client.install_id() == first
