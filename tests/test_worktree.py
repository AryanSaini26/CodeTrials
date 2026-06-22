from pathlib import Path

import pytest

from codetrials.git import GitError, WorktreeManager, discover_repository
from tests.git_helpers import create_repository, git


def test_creates_detached_worktree_and_cleans_it_up(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    repository = discover_repository(root)
    manager = WorktreeManager(root)

    worktree = manager.create("run-001", repository.base_commit)

    assert (worktree / "tracked.txt").read_text(encoding="utf-8") == "base\n"
    symbolic_ref = git(worktree, "symbolic-ref", "-q", "HEAD", check=False)
    assert symbolic_ref.returncode != 0

    manager.cleanup("run-001")
    manager.cleanup("run-001")
    assert not worktree.exists()


def test_rejects_unsafe_run_id(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    manager = WorktreeManager(root)

    with pytest.raises(GitError, match="unsafe run id"):
        manager.create("../escape", "HEAD")
