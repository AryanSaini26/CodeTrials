"""Tests for snapshot and rollback (Phase 17)."""

from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.kernel.runner import create_execution_cell
from codetrials.kernel.snapshot import (
    RollbackError,
    create_snapshot,
    list_snapshots,
    rollback,
    workspace_diff,
)


def _repo(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    return tmp_path


def test_snapshot_created(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    cell = create_execution_cell(repo, backend="local-sim")
    snapshot = create_snapshot(repo, cell.cell_id)
    assert snapshot.snapshot_id.startswith("snap_")
    assert snapshot.kind in ("git", "hash")
    assert len(snapshot.workspace_hash) == 64
    assert [s.snapshot_id for s in list_snapshots(repo, cell.cell_id)] == [snapshot.snapshot_id]


def test_workspace_diff_detects_change(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    cell = create_execution_cell(repo, backend="local-sim")
    (repo / "a.py").write_text("print(1)\n", encoding="utf-8")
    create_snapshot(repo, cell.cell_id)
    (repo / "a.py").write_text("print(2)\n", encoding="utf-8")
    create_snapshot(repo, cell.cell_id)
    diff = workspace_diff(repo, cell.cell_id)
    assert diff.changed is True
    assert diff.from_hash != diff.to_hash


def test_rollback_requires_confirmation(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    cell = create_execution_cell(repo, backend="local-sim")
    create_snapshot(repo, cell.cell_id)
    with pytest.raises(RollbackError):
        rollback(repo, cell.cell_id, confirm=False)
    # With confirmation it succeeds.
    snapshot = rollback(repo, cell.cell_id, confirm=True)
    assert snapshot.snapshot_id


def test_rollback_without_snapshots(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    cell = create_execution_cell(repo, backend="local-sim")
    with pytest.raises(RollbackError):
        rollback(repo, cell.cell_id, confirm=True)
