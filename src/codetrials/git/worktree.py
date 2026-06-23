"""Detached Git worktree lifecycle management."""

from __future__ import annotations

import re
import shutil
import threading
from pathlib import Path

from codetrials.git.repo import GitError, run_git

_SAFE_RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
# Git serializes worktree metadata internally, but concurrent `worktree add`
# and `prune` can still race. A process-wide lock keeps parallel runs safe.
_GIT_LOCK = threading.RLock()


class WorktreeManager:
    """Create and remove CodeTrials-owned detached worktrees."""

    def __init__(self, repository_root: Path) -> None:
        self.repository_root = repository_root.resolve()
        self.worktree_root = self.repository_root / ".codetrials" / "worktrees"

    def create(self, run_id: str, base_commit: str) -> Path:
        """Create a detached worktree at a resolved commit."""
        self._validate_run_id(run_id)
        path = self.worktree_root / run_id
        if path.exists():
            raise GitError(f"worktree path already exists: {path}")
        self.worktree_root.mkdir(parents=True, exist_ok=True)

        with _GIT_LOCK:
            result = run_git(
                self.repository_root,
                "worktree",
                "add",
                "--detach",
                str(path),
                base_commit,
            )
        if result.returncode != 0:
            if path.exists():
                shutil.rmtree(path)
            raise GitError(f"failed to create worktree {run_id}: {result.stderr.strip()}")
        return path

    def cleanup(self, run_id: str) -> None:
        """Remove a managed worktree; repeated cleanup is safe."""
        self._validate_run_id(run_id)
        path = self.worktree_root / run_id
        with _GIT_LOCK:
            registered = self._is_registered(path)
            if registered:
                result = run_git(self.repository_root, "worktree", "remove", "--force", str(path))
                if result.returncode != 0:
                    raise GitError(f"failed to remove worktree {run_id}: {result.stderr.strip()}")
            elif path.exists():
                shutil.rmtree(path)
            run_git(self.repository_root, "worktree", "prune")

    def cleanup_all(self) -> int:
        """Remove every safely named worktree under the managed root."""
        if not self.worktree_root.exists():
            return 0
        root = self.worktree_root.resolve()
        removed = 0
        for path in tuple(self.worktree_root.iterdir()):
            if path.is_symlink() or not path.resolve().is_relative_to(root):
                raise GitError(f"refusing unsafe worktree path: {path}")
            self._validate_run_id(path.name)
            self.cleanup(path.name)
            removed += 1
        return removed

    def _is_registered(self, path: Path) -> bool:
        result = run_git(self.repository_root, "worktree", "list", "--porcelain")
        if result.returncode != 0:
            raise GitError(f"failed to list worktrees: {result.stderr.strip()}")
        marker = f"worktree {path.resolve()}"
        return marker in result.stdout.splitlines()

    @staticmethod
    def _validate_run_id(run_id: str) -> None:
        if not _SAFE_RUN_ID.fullmatch(run_id):
            raise GitError(f"unsafe run id: {run_id!r}")
