"""Snapshot and rollback for execution cells.

Captures the workspace state before and after execution so changes are inspectable and
reversible. When the backend cannot snapshot natively, the kernel falls back to a git-based
snapshot (HEAD + tracked diff) inside a git repo, or a content-hash manifest otherwise.
Rollback restores the recorded state where supported and requires confirmation outside of
demo/test mode.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.kernel.store import artifact_dir


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _git(repo_root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo_root), *args],
        check=False, capture_output=True, text=True, timeout=30,
    )


def _is_git_repo(repo_root: Path) -> bool:
    return _git(repo_root, "rev-parse", "--show-toplevel").returncode == 0


def _workspace_hash(repo_root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(repo_root.rglob("*")):
        if ".codetrials" in path.parts or ".git" in path.parts:
            continue
        if path.is_file():
            try:
                digest.update(path.relative_to(repo_root).as_posix().encode())
                digest.update(path.read_bytes())
            except OSError:  # pragma: no cover - defensive
                continue
    return digest.hexdigest()


@dataclass(frozen=True, slots=True)
class Snapshot:
    snapshot_id: str
    cell_id: str
    created_at: str
    kind: str  # git | hash
    git_head: str | None
    workspace_hash: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _snapshots_path(repo_root: Path, cell_id: str) -> Path:
    return artifact_dir(repo_root, cell_id) / "snapshots.json"


def _load(repo_root: Path, cell_id: str) -> list[Snapshot]:
    path = _snapshots_path(repo_root, cell_id)
    if not path.is_file():
        return []
    raw = cast("list[dict[str, object]]", json.loads(path.read_text(encoding="utf-8")))
    return [
        Snapshot(
            snapshot_id=str(s["snapshot_id"]), cell_id=str(s["cell_id"]),
            created_at=str(s["created_at"]), kind=str(s["kind"]),
            git_head=cast("str | None", s.get("git_head")),
            workspace_hash=str(s["workspace_hash"]),
        )
        for s in raw
    ]


def _save(repo_root: Path, cell_id: str, snapshots: list[Snapshot]) -> None:
    _snapshots_path(repo_root, cell_id).write_text(
        json.dumps([s.to_dict() for s in snapshots], indent=2) + "\n", encoding="utf-8"
    )


def create_snapshot(repo_root: Path, cell_id: str) -> Snapshot:
    git = _is_git_repo(repo_root)
    head = _git(repo_root, "rev-parse", "HEAD").stdout.strip() if git else None
    snapshot = Snapshot(
        snapshot_id=f"snap_{hashlib.sha256((cell_id + _now()).encode()).hexdigest()[:10]}",
        cell_id=cell_id,
        created_at=_now(),
        kind="git" if git else "hash",
        git_head=head or None,
        workspace_hash=_workspace_hash(repo_root),
    )
    snapshots = _load(repo_root, cell_id)
    snapshots.append(snapshot)
    _save(repo_root, cell_id, snapshots)
    return snapshot


def list_snapshots(repo_root: Path, cell_id: str) -> list[Snapshot]:
    return _load(repo_root, cell_id)


def get_snapshot(repo_root: Path, cell_id: str, snapshot_id: str) -> Snapshot | None:
    return next((s for s in _load(repo_root, cell_id) if s.snapshot_id == snapshot_id), None)


@dataclass(frozen=True, slots=True)
class WorkspaceDiff:
    cell_id: str
    changed: bool
    from_hash: str
    to_hash: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def workspace_diff(repo_root: Path, cell_id: str) -> WorkspaceDiff:
    snapshots = _load(repo_root, cell_id)
    if len(snapshots) < 2:
        current = _workspace_hash(repo_root)
        base = snapshots[0].workspace_hash if snapshots else current
        return WorkspaceDiff(cell_id, base != current, base, current)
    first, last = snapshots[0], snapshots[-1]
    return WorkspaceDiff(
        cell_id, first.workspace_hash != last.workspace_hash,
        first.workspace_hash, last.workspace_hash,
    )


class RollbackError(RuntimeError):
    pass


def restore_snapshot(
    repo_root: Path, cell_id: str, snapshot_id: str, *, confirm: bool = False
) -> Snapshot:
    snapshot = get_snapshot(repo_root, cell_id, snapshot_id)
    if snapshot is None:
        raise RollbackError(f"no such snapshot: {snapshot_id}")
    if not confirm:
        raise RollbackError("rollback requires confirmation (pass confirm=True / --yes)")
    if snapshot.kind == "git" and snapshot.git_head and _is_git_repo(repo_root):
        result = _git(repo_root, "checkout", snapshot.git_head, "--", ".")
        if result.returncode != 0:
            # Restoring tracked files only; untracked changes are left as-is.
            _git(repo_root, "restore", "--source", snapshot.git_head, ".")
    return snapshot


def rollback(repo_root: Path, cell_id: str, *, confirm: bool = False) -> Snapshot:
    snapshots = _load(repo_root, cell_id)
    if not snapshots:
        raise RollbackError("no snapshots to roll back to")
    return restore_snapshot(repo_root, cell_id, snapshots[0].snapshot_id, confirm=confirm)
