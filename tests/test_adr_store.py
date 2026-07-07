# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 2: ADR CLI storage — init/status/doctor/clean and record round-trips."""

from __future__ import annotations

from pathlib import Path

from codetrials.adr import reasons
from codetrials.adr.store import (
    RECORD_KINDS,
    clean,
    doctor,
    init_layout,
    is_initialized,
    latest_key,
    list_records,
    load_latest,
    load_record,
    save_latest,
    save_record,
    status_summary,
)


def test_init_creates_layout(tmp_path: Path) -> None:
    assert not is_initialized(tmp_path)
    base = init_layout(tmp_path)
    assert base.is_dir()
    assert is_initialized(tmp_path)
    for kind in RECORD_KINDS:
        assert (base / kind).is_dir()
    assert (base / "latest" / "reports").is_dir()


def test_latest_round_trip(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_latest(tmp_path, "agent-sessions.json", {"sessions": []})
    assert load_latest(tmp_path, "agent-sessions.json") == {"sessions": []}
    save_latest(tmp_path, "detection-pack.yaml", "profile: github-mcp-ci\n")
    assert load_latest(tmp_path, "detection-pack.yaml") == "profile: github-mcp-ci\n"


def test_record_round_trip_and_latest(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_record(tmp_path, "sessions", "sess1", {"session_id": "sess1"})
    save_record(tmp_path, "sessions", "sess2", {"session_id": "sess2"})
    assert latest_key(tmp_path, "sessions") == "sess2"
    assert load_record(tmp_path, "sessions", "latest") == {"session_id": "sess2"}
    assert len(list_records(tmp_path, "sessions")) == 2


def test_status_summary(tmp_path: Path) -> None:
    init_layout(tmp_path)
    summary = status_summary(tmp_path)
    assert summary["initialized"] is True
    assert summary["telemetry-manifest.json"] is False


def test_doctor_states(tmp_path: Path) -> None:
    assert doctor(tmp_path)["state"] == "adr_detection_failed"
    init_layout(tmp_path)
    result = doctor(tmp_path)
    assert result["state"] == "adr_telemetry_ingested"
    assert result["required_missing"] == 2


def test_clean_dry_run_and_confirm(tmp_path: Path) -> None:
    init_layout(tmp_path)
    targets = clean(tmp_path, confirm=False)
    assert targets
    assert is_initialized(tmp_path)
    clean(tmp_path, confirm=True)
    assert not is_initialized(tmp_path)


def test_reason_codes_registered() -> None:
    assert reasons.is_reason("ADR_SESSION_CRITICAL")
    code = reasons.reason("ADR_SECRET_TO_NETWORK_FLOW")
    assert code is not None and code.severity == "critical"
    assert len(reasons.ADR_REASON_CODES) == 15
    worst = reasons.worst_session_state(("session_clean", "session_high_risk"))
    assert worst == "session_high_risk"
    assert reasons.is_mutating("revoke_credential")
    assert not reasons.is_mutating("watch_session")
