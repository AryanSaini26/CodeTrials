"""Tests for the AppSec twin storage and validation reasons (Phase 2)."""

from __future__ import annotations

from pathlib import Path

from codetrials.appsec_twin.store import (
    SUBDIRS,
    clean,
    init_layout,
    is_initialized,
    latest_dir,
    load_latest,
    repo_ref_hash,
    save_latest,
    status_summary,
)
from codetrials.validation.reasons import (
    VALIDATION_REASON_CODES,
    is_reason,
    reason,
    worst_decision,
)


def test_init_creates_layout(tmp_path: Path) -> None:
    assert not is_initialized(tmp_path)
    base = init_layout(tmp_path)
    assert is_initialized(tmp_path)
    assert (base / "latest").is_dir()
    for name in SUBDIRS:
        assert (base / name).is_dir()


def test_save_and_load_latest(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_latest(tmp_path, "surface.json", {"surface_id": "ctsurf_x"})
    loaded = load_latest(tmp_path, "surface.json")
    assert isinstance(loaded, dict)
    assert loaded["surface_id"] == "ctsurf_x"
    assert (latest_dir(tmp_path) / "surface.json").is_file()


def test_status_summary(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_latest(tmp_path, "surface.json", {})
    summary = status_summary(tmp_path)
    assert summary["surface.json"] is True
    assert summary["auth-model.json"] is False
    assert summary["campaigns"] == 0


def test_clean_dry_run(tmp_path: Path) -> None:
    init_layout(tmp_path)
    targets = clean(tmp_path, confirm=False)
    assert targets
    assert is_initialized(tmp_path)
    clean(tmp_path, confirm=True)
    assert not is_initialized(tmp_path)


def test_repo_ref_hash_stable(tmp_path: Path) -> None:
    assert repo_ref_hash(tmp_path) == repo_ref_hash(tmp_path)
    assert len(repo_ref_hash(tmp_path)) == 64


def test_validation_reasons() -> None:
    assert len(VALIDATION_REASON_CODES) == 11
    assert is_reason("IDOR_VALIDATED")
    rc = reason("AUTH_BYPASS_VALIDATED")
    assert rc is not None
    assert rc.default_decision == "block"
    assert reason("NOPE") is None


def test_worst_decision() -> None:
    assert worst_decision(("EXPLOITABILITY_NOT_REPRODUCED",)) == "warn"
    assert worst_decision(("EXPLOITABILITY_NOT_REPRODUCED", "IDOR_VALIDATED")) == "block"
    assert worst_decision(()) == "allow"
