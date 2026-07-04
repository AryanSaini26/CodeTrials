# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 2: rollout storage layout, latest pointers, records, status, and clean."""

from __future__ import annotations

from pathlib import Path

from codetrials.rollout.store import (
    RECORD_KINDS,
    clean,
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


def test_init_and_status(tmp_path: Path) -> None:
    assert not is_initialized(tmp_path)
    init_layout(tmp_path)
    assert is_initialized(tmp_path)
    for kind in RECORD_KINDS:
        assert (tmp_path / ".codetrials" / "rollout" / kind).is_dir()
    summary = status_summary(tmp_path)
    assert summary["initialized"] is True


def test_latest_and_records(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_latest(tmp_path, "adoption.json", {"adoption_stage": "high_adoption"})
    assert load_latest(tmp_path, "adoption.json") == {"adoption_stage": "high_adoption"}
    save_record(tmp_path, "analyses", "x1", {"a": 1})
    assert latest_key(tmp_path, "analyses") == "x1"
    assert load_record(tmp_path, "analyses", "latest") == {"a": 1}
    assert len(list_records(tmp_path, "analyses")) == 1


def test_clean_dry_run_and_confirm(tmp_path: Path) -> None:
    init_layout(tmp_path)
    assert clean(tmp_path, confirm=False)  # dry-run lists targets, keeps dir
    assert is_initialized(tmp_path)
    clean(tmp_path, confirm=True)
    assert not is_initialized(tmp_path)
