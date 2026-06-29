"""Tests for the remediation storage layout and reason codes (Phase 2)."""

from __future__ import annotations

from pathlib import Path

from codetrials.remediation.reasons import (
    REMEDIATION_REASON_CODES,
    is_reason,
    reason,
    worst_decision,
)
from codetrials.remediation.store import (
    SUBDIRS,
    clean,
    init_layout,
    is_initialized,
    latest_key,
    list_records,
    load_record,
    save_record,
    status_summary,
)


def test_init_creates_layout(tmp_path: Path) -> None:
    assert not is_initialized(tmp_path)
    base = init_layout(tmp_path)
    assert is_initialized(tmp_path)
    for name in SUBDIRS:
        assert (base / name).is_dir()


def test_save_and_load_record(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_record(tmp_path, "findings", "ctfnd_1", {"finding_id": "ctfnd_1"})
    loaded = load_record(tmp_path, "findings", "ctfnd_1")
    assert isinstance(loaded, dict)
    assert loaded["finding_id"] == "ctfnd_1"
    assert latest_key(tmp_path, "findings") == "ctfnd_1"
    assert len(list_records(tmp_path, "findings")) == 1


def test_status_summary(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_record(tmp_path, "findings", "ctfnd_1", {})
    save_record(tmp_path, "plans", "ctplan_1", {})
    summary = status_summary(tmp_path)
    assert summary["findings"] == 1
    assert summary["plans"] == 1
    assert summary["proofs"] == 0


def test_clean_is_dry_run_by_default(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_record(tmp_path, "findings", "ctfnd_1", {})
    targets = clean(tmp_path, confirm=False)
    assert targets  # reports what would be removed
    assert is_initialized(tmp_path)  # nothing deleted
    clean(tmp_path, confirm=True)
    assert not is_initialized(tmp_path)


def test_reason_registry() -> None:
    assert len(REMEDIATION_REASON_CODES) == 11
    assert is_reason("PATCH_DOES_NOT_FIX_FINDING")
    rc = reason("TEST_WEAKENING_DURING_REMEDIATION")
    assert rc is not None
    assert rc.default_decision == "block"
    assert rc.severity == "critical"
    assert reason("NOT_A_CODE") is None


def test_worst_decision() -> None:
    assert worst_decision(("FINDING_FALSE_POSITIVE_CANDIDATE",)) == "warn"
    assert worst_decision(
        ("FINDING_FALSE_POSITIVE_CANDIDATE", "PATCH_DOES_NOT_FIX_FINDING")
    ) == "block"
    assert worst_decision(()) == "allow"
