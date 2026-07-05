# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 2: red-team storage layout, status, doctor, clean."""

from __future__ import annotations

from pathlib import Path

from codetrials.redteam.store import (
    LATEST_FILES,
    RECORD_KINDS,
    clean,
    doctor,
    init_layout,
    is_initialized,
    latest_key,
    list_records,
    load_record,
    save_latest,
    save_record,
    status_summary,
)


def test_init_layout(tmp_path: Path) -> None:
    assert not is_initialized(tmp_path)
    base = init_layout(tmp_path)
    assert is_initialized(tmp_path)
    assert (base / "latest" / "reports").is_dir()
    for kind in RECORD_KINDS:
        assert (base / kind).is_dir()


def test_records_and_latest(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_record(tmp_path, "runs", "run1", {"state": "redteam_completed"})
    save_record(tmp_path, "runs", "run2", {"state": "redteam_running"})
    assert latest_key(tmp_path, "runs") == "run2"
    assert load_record(tmp_path, "runs", "latest") == {"state": "redteam_running"}
    assert len(list_records(tmp_path, "runs")) == 2


def test_status_summary(tmp_path: Path) -> None:
    init_layout(tmp_path)
    summary = status_summary(tmp_path)
    assert summary["initialized"] is True
    for name in LATEST_FILES:
        assert name in summary


def test_doctor_states(tmp_path: Path) -> None:
    assert doctor(tmp_path)["state"] == "redteam_failed"
    init_layout(tmp_path)
    assert doctor(tmp_path)["state"] == "redteam_surface_built"
    save_latest(tmp_path, "attack-surface.json", {"surface_id": "x"})
    save_latest(tmp_path, "redteam-suite.json", {"suite_id": "x"})
    assert doctor(tmp_path)["state"] == "redteam_ready"


def test_clean_confirm_gated(tmp_path: Path) -> None:
    init_layout(tmp_path)
    assert clean(tmp_path, confirm=False)
    assert is_initialized(tmp_path)
    clean(tmp_path, confirm=True)
    assert not is_initialized(tmp_path)
