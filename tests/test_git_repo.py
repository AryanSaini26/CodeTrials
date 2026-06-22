from pathlib import Path

import pytest

from codetrials.git import GitError, discover_repository
from tests.git_helpers import create_repository, git


def test_discovers_repository_and_commit(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")

    repository = discover_repository(root)

    assert repository.root == root.resolve()
    assert repository.base_commit == git(root, "rev-parse", "HEAD").stdout.strip()
    assert repository.dirty is False


def test_rejects_dirty_repository_by_default(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    (root / "untracked.txt").write_text("change\n", encoding="utf-8")

    with pytest.raises(GitError, match="repository has staged, unstaged, or untracked changes"):
        discover_repository(root)

    assert discover_repository(root, allow_dirty=True).dirty is True


def test_rejects_unknown_base_ref(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")

    with pytest.raises(GitError, match="could not resolve base ref"):
        discover_repository(root, base_ref="missing")

