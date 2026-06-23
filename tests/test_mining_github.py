from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.config import load_suite
from codetrials.mining import (
    GitHubError,
    fetch_merged_pull_requests,
    render_suite_yaml,
    suite_from_pull_requests,
)

_PULLS = [
    {
        "number": 42,
        "title": "fix: correct auth token expiry",
        "body": "Fixes the refresh bug.",
        "merged_at": "2026-05-01T00:00:00Z",
        "merge_commit_sha": "m" * 40,
        "base": {"sha": "b" * 40},
    },
    {
        "number": 7,
        "title": "chore: not merged",
        "body": "",
        "merged_at": None,
        "merge_commit_sha": "",
        "base": {"sha": "c" * 40},
    },
]
_FILES = {
    42: [{"filename": "src/auth/session.py"}, {"filename": "tests/test_session.py"}],
}


def _fake_opener(url: str, headers: dict[str, str]) -> bytes:
    if "/pulls/42/files" in url:
        return json.dumps(_FILES[42]).encode("utf-8")
    if url.endswith("/files") or "/files?" in url:
        return b"[]"
    if "/pulls" in url:
        return json.dumps(_PULLS).encode("utf-8")
    raise AssertionError(f"unexpected url {url}")


def test_fetch_merged_pull_requests_filters_unmerged() -> None:
    pulls = fetch_merged_pull_requests("owner/name", limit=10, opener=_fake_opener)
    assert len(pulls) == 1
    pull = pulls[0]
    assert pull.number == 42
    assert pull.base_sha == "b" * 40
    assert pull.files == ("src/auth/session.py", "tests/test_session.py")


def test_invalid_repo_is_rejected() -> None:
    with pytest.raises(GitHubError):
        fetch_merged_pull_requests("not-a-repo", opener=_fake_opener)


def test_cache_avoids_second_call(tmp_path: Path) -> None:
    calls = {"n": 0}

    def counting(url: str, headers: dict[str, str]) -> bytes:
        calls["n"] += 1
        return _fake_opener(url, headers)

    fetch_merged_pull_requests("owner/name", limit=10, opener=counting, cache_dir=tmp_path)
    first = calls["n"]
    fetch_merged_pull_requests("owner/name", limit=10, opener=counting, cache_dir=tmp_path)
    assert calls["n"] == first  # served entirely from cache


def test_suite_from_pull_requests_validates(tmp_path: Path) -> None:
    pulls = fetch_merged_pull_requests("owner/name", limit=10, opener=_fake_opener)
    suite = suite_from_pull_requests(pulls, repo="owner/name", repo_path=".")
    assert len(suite.tasks) == 1
    task = suite.tasks[0]
    assert task.base_ref == "b" * 40
    assert task.reference_ref == "m" * 40
    assert "github" in task.tags

    suite_path = tmp_path / "github.yaml"
    suite_path.write_text(render_suite_yaml(suite), encoding="utf-8")
    loaded = load_suite(suite_path)
    assert loaded.tasks
