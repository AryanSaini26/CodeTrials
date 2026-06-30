"""Tests for the Release Assurance command group and storage (Phase 2)."""

from __future__ import annotations

from pathlib import Path

from codetrials.release_assurance.reasons import (
    RELEASE_DECISIONS,
    RELEASE_REASON_CODES,
    worst_decision,
)
from codetrials.release_assurance.store import (
    init_layout,
    is_initialized,
    list_records,
    load_record,
    save_record,
    status_summary,
)


def test_init_creates_layout(tmp_path: Path) -> None:
    assert not is_initialized(tmp_path)
    init_layout(tmp_path)
    assert is_initialized(tmp_path)
    base = tmp_path / ".codetrials" / "release-assurance"
    assert (base / "latest").is_dir()
    for kind in ("releases", "attestations", "outcomes", "monitor-packs", "simulations"):
        assert (base / kind).is_dir()


def test_records_roundtrip(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_record(tmp_path, "releases", "ctrel_1", {"release_candidate_id": "ctrel_1"})
    assert load_record(tmp_path, "releases", "ctrel_1") == {"release_candidate_id": "ctrel_1"}
    assert load_record(tmp_path, "releases", "latest") == {"release_candidate_id": "ctrel_1"}
    assert len(list_records(tmp_path, "releases")) == 1


def test_status_summary(tmp_path: Path) -> None:
    init_layout(tmp_path)
    summary = status_summary(tmp_path)
    assert summary["initialized"] is True
    assert summary["releases"] == 0


def test_reason_registry() -> None:
    codes = {r.code for r in RELEASE_REASON_CODES}
    assert "MISSING_ACV_EVIDENCE" in codes
    assert "POST_RELEASE_ERROR_SPIKE" in codes
    assert len(RELEASE_REASON_CODES) == 11
    for rc in RELEASE_REASON_CODES:
        assert rc.default_decision in RELEASE_DECISIONS


def test_worst_decision() -> None:
    assert worst_decision(()) == "release_allowed"
    assert worst_decision(("CANARY_REQUIRED",)) == "release_allowed_with_monitoring"
    assert worst_decision(
        ("CANARY_REQUIRED", "MISSING_ACV_EVIDENCE")
    ) == "release_blocked"
    assert worst_decision(
        ("MISSING_ACV_EVIDENCE", "POST_RELEASE_ERROR_SPIKE")
    ) == "release_rollback_required"
