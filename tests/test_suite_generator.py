from __future__ import annotations

from pathlib import Path

from codetrials.config import load_suite
from codetrials.mining import generate_suite, mine_commits, render_suite_yaml
from codetrials.mining.models import (
    CommitCandidate,
    FileChange,
    GeneratedSuite,
    GeneratedTask,
)
from tests.git_helpers import git


def _candidate(sha: str, parent: str, subject: str) -> CommitCandidate:
    return CommitCandidate(
        sha=sha,
        parent_sha=parent,
        subject=subject,
        body="",
        author="Tester",
        committed_at="2026-01-01T00:00:00+00:00",
        is_merge=False,
        files=(
            FileChange("src/auth/session.py", "modified", 5, 2),
            FileChange("tests/test_session.py", "modified", 8, 0),
        ),
        score=5.0,
        reasons=("keywords: bugfix",),
    )


def test_generate_suite_builds_tasks() -> None:
    commits = (_candidate("a" * 40, "b" * 40, "fix: token expiry bug"),)
    suite = generate_suite(commits, name="mined")
    assert len(suite.tasks) == 1
    task = suite.tasks[0]
    assert task.id.startswith("mined-")
    assert task.base_ref == "b" * 40
    assert "bugfix" in task.tags
    assert "src/auth/**" in task.allowed_globs


def test_generated_yaml_validates(tmp_path: Path) -> None:
    commits = (
        _candidate("a" * 40, "b" * 40, "fix: token expiry"),
        _candidate("c" * 40, "d" * 40, "refactor: simplify session"),
    )
    suite = generate_suite(commits, repo_path="..")
    yaml_text = render_suite_yaml(suite)
    suite_path = tmp_path / "generated.yaml"
    suite_path.write_text(yaml_text, encoding="utf-8")
    loaded = load_suite(suite_path)
    assert loaded.version == "0.1"
    assert len(loaded.tasks) == 2
    assert {task.id for task in loaded.tasks} == {task.id for task in suite.tasks}


def test_generate_suite_skips_rejected() -> None:
    rejected = CommitCandidate(
        sha="e" * 40,
        parent_sha="f" * 40,
        subject="merge branch",
        body="",
        author="Tester",
        committed_at="2026-01-01T00:00:00+00:00",
        is_merge=True,
        files=(),
        rejected=True,
        rejection_reason="merge commit",
    )
    suite = generate_suite((rejected,))
    assert suite.tasks == ()
    assert suite.skipped == (rejected,)


def test_end_to_end_generation_validates(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.name", "T")
    git(repo, "config", "user.email", "t@t.local")
    (repo / "src").mkdir()
    (repo / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "init")
    (repo / "src" / "app.py").write_text("x = 2\n", encoding="utf-8")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_app.py").write_text("def test():\n    assert True\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "fix: correct calculation bug")

    commits = mine_commits(repo, since="365d", limit=10)
    suite = generate_suite(commits, repo_path="..")
    suite_path = tmp_path / "generated.yaml"
    suite_path.write_text(render_suite_yaml(suite), encoding="utf-8")
    loaded = load_suite(suite_path)
    assert loaded.tasks


def test_generated_suite_dataclass_defaults() -> None:
    empty = GeneratedSuite(name="x", repo_path="..")
    assert empty.tasks == ()
    task = GeneratedTask(
        id="t",
        title="t",
        prompt="p",
        base_ref="a",
        reference_ref="b",
        tags=("mined",),
        allowed_globs=(),
        source_subject="s",
        score=1.0,
    )
    assert task.reference_ref == "b"
