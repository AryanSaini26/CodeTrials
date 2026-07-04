# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 2: Skillchain storage."""

from __future__ import annotations

from pathlib import Path

from codetrials.skillchain.store import (
    RECORD_KINDS,
    clean,
    init_layout,
    is_initialized,
    save_latest,
    save_record,
    status_summary,
)


def test_init_and_status(tmp_path: Path) -> None:
    assert not is_initialized(tmp_path)
    init_layout(tmp_path)
    assert is_initialized(tmp_path)
    for kind in RECORD_KINDS:
        assert (tmp_path / ".codetrials" / "skillchain" / kind).is_dir()
    save_latest(tmp_path, "package-manifest.json", {"name": "x"})
    summary = status_summary(tmp_path)
    assert summary["initialized"] is True
    assert summary["package-manifest.json"] is True


def test_records_and_clean(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_record(tmp_path, "packages", "k1", {"name": "x"})
    assert clean(tmp_path, confirm=False)  # dry-run returns targets, does not delete
    assert is_initialized(tmp_path)
    assert clean(tmp_path, confirm=True)
    assert not is_initialized(tmp_path)
