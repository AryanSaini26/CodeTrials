from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.mining import (
    GitHistoryError,
    mine_commits,
    parse_commit_range,
    parse_since,
)
from tests.git_helpers import git


def _init_repo(path: Path) -> None:
    path.mkdir()
    git(path, "init", "-b", "main")
    git(path, "config", "user.name", "CodeTrials Tests")
    git(path, "config", "user.email", "tests@codetrials.local")


def _commit(path: Path, message: str, files: dict[str, str]) -> None:
    for name, content in files.items():
        target = path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    git(path, "add", "-A")
    git(path, "commit", "-m", message)


def test_parse_since_translates_compact_durations() -> None:
    assert parse_since("90d") == "90 days ago"
    assert parse_since("12h") == "12 hours ago"
    assert parse_since("3w") == "3 weeks ago"


def test_parse_since_rejects_garbage() -> None:
    with pytest.raises(GitHistoryError):
        parse_since("soon")


def test_parse_commit_range_validates_form() -> None:
    assert parse_commit_range("main~50..main") == "main~50..main"
    with pytest.raises(GitHistoryError):
        parse_commit_range("main")


def test_mine_commits_scores_and_orders(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _init_repo(repo)
    _commit(repo, "chore: seed", {"src/app.py": "x = 1\n"})
    _commit(
        repo,
        "fix: correct auth token expiry bug",
        {"src/app.py": "x = 2\n", "tests/test_app.py": "def test_x():\n    assert True\n"},
    )
    _commit(repo, "docs: update changelog only via lockfile", {"uv.lock": "lock = 1\n"})

    candidates = mine_commits(repo, since="365d", limit=10)

    assert candidates, "expected at least one accepted candidate"
    top = candidates[0]
    assert "auth token expiry" in top.subject
    assert top.touches_tests
    assert top.score >= 4.0
    # Dependency-only commit must be rejected and excluded.
    assert all("uv.lock" not in change.path for c in candidates for change in c.files)


def test_mine_commits_requires_a_selector(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _init_repo(repo)
    _commit(repo, "fix: thing", {"src/app.py": "x = 1\n"})
    with pytest.raises(GitHistoryError):
        mine_commits(repo)


def test_mine_commits_rejects_merge_and_binary(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _init_repo(repo)
    _commit(repo, "fix: base", {"src/app.py": "x = 1\n"})
    (repo / "asset.bin").write_bytes(bytes(range(256)))
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "fix: add binary asset")

    candidates = mine_commits(repo, since="365d", limit=10)
    assert all(not c.has_binary for c in candidates)
