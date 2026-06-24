from __future__ import annotations

import json
from pathlib import Path

from codetrials.ingest import IngestStore, ingest_local_diff, verify_work
from tests.git_helpers import git


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.name", "T")
    git(repo, "config", "user.email", "t@t.local")
    (repo / "value.txt").write_text("1\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "base")
    return repo


def test_verify_work_diff_only(tmp_path: Path) -> None:
    diff = tmp_path / "d.patch"
    diff.write_text(
        "diff --git a/app.py b/app.py\n--- a/app.py\n+++ b/app.py\n@@ -1 +1,2 @@\n x=1\n+y=2\n",
        encoding="utf-8",
    )
    store = IngestStore(tmp_path)
    item = ingest_local_diff(store, diff_path=diff, agent_name="codex")
    result = verify_work(store, item, repo_root=tmp_path)
    assert result.mode == "diff-only"
    assert result.independent_pass is True
    assert (store.work_dir(item.id) / "verification.json").is_file()


def test_verify_work_checkout_runs_checks(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    # A diff that changes value.txt from 1 to 2.
    diff = tmp_path / "change.patch"
    diff.write_text(
        "diff --git a/value.txt b/value.txt\n--- a/value.txt\n+++ b/value.txt\n"
        "@@ -1 +1 @@\n-1\n+2\n",
        encoding="utf-8",
    )
    store = IngestStore(repo)
    item = ingest_local_diff(store, diff_path=diff, agent_name="codex", repo_path=repo)
    result = verify_work(
        store,
        item,
        repo_root=repo,
        verify_commands=("grep -q 2 value.txt",),
        base_ref="HEAD",
    )
    assert result.mode == "checkout"
    assert result.applied is True
    assert result.independent_pass is True
    assert result.checks[0].passed


def test_verify_work_reports_failing_check(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    diff = tmp_path / "change.patch"
    diff.write_text(
        "diff --git a/value.txt b/value.txt\n--- a/value.txt\n+++ b/value.txt\n"
        "@@ -1 +1 @@\n-1\n+2\n",
        encoding="utf-8",
    )
    store = IngestStore(repo)
    item = ingest_local_diff(store, diff_path=diff, agent_name="codex", repo_path=repo)
    result = verify_work(
        store, item, repo_root=repo, verify_commands=("grep -q 99 value.txt",), base_ref="HEAD"
    )
    assert result.applied is True
    assert result.independent_pass is False
    payload = json.loads((store.work_dir(item.id) / "verification.json").read_text())
    assert payload["independent_pass"] is False


def test_verify_work_handles_non_applying_diff(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    diff = tmp_path / "bad.patch"
    diff.write_text(
        "diff --git a/missing.txt b/missing.txt\n--- a/missing.txt\n+++ b/missing.txt\n"
        "@@ -1 +1 @@\n-old\n+new\n",
        encoding="utf-8",
    )
    store = IngestStore(repo)
    item = ingest_local_diff(store, diff_path=diff, agent_name="codex", repo_path=repo)
    result = verify_work(
        store, item, repo_root=repo, verify_commands=("true",), base_ref="HEAD"
    )
    assert result.applied is False
    assert result.independent_pass is False
    assert result.note
