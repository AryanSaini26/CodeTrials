from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.mining import (
    assess_commit_quality,
    generate_suite,
    inspect_suite_document,
    meets_quality,
    promote_suite_document,
    seeds_from_changelog,
    seeds_from_issues,
    validate_suite,
)
from codetrials.mining.models import CommitCandidate, FileChange
from tests.git_helpers import git


def _candidate(
    sha: str, files: tuple[FileChange, ...], subject: str = "fix: thing"
) -> CommitCandidate:
    return CommitCandidate(
        sha=sha,
        parent_sha=f"{sha}~1",
        subject=subject,
        body="",
        author="a",
        committed_at="2026-01-01T00:00:00Z",
        is_merge=False,
        files=files,
    )


def test_quality_gold_for_focused_source_and_tests() -> None:
    candidate = _candidate(
        "a",
        (
            FileChange("src/a.py", "M", 10, 2),
            FileChange("tests/test_a.py", "M", 8, 0),
        ),
    )
    assert assess_commit_quality(candidate).tier == "gold"


def test_quality_silver_without_tests() -> None:
    candidate = _candidate("b", (FileChange("src/a.py", "M", 10, 2),))
    assert assess_commit_quality(candidate).tier == "silver"


def test_quality_bronze_for_large_change() -> None:
    candidate = _candidate("c", (FileChange("src/a.py", "M", 5000, 0),))
    assert assess_commit_quality(candidate).tier == "bronze"


def test_meets_quality_ordering() -> None:
    assert meets_quality("gold", "silver")
    assert not meets_quality("bronze", "silver")
    assert not meets_quality("unrated", "bronze")


def test_generate_suite_min_quality_filters() -> None:
    gold = _candidate(
        "a1b2",
        (FileChange("src/a.py", "M", 5, 0), FileChange("tests/test_a.py", "M", 5, 0)),
    )
    bronze = _candidate("c3d4", (FileChange("src/b.py", "M", 5000, 0),))
    suite = generate_suite((gold, bronze), min_quality="silver")
    assert len(suite.tasks) == 1
    assert suite.tasks[0].quality == "gold"
    assert any("quality:gold" in task.tags for task in suite.tasks)


def test_seeds_from_changelog(tmp_path: Path) -> None:
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(
        "# Changelog\n\n## [1.2.0]\n- Fix crash when parsing empty input\n"
        "- Add support for YAML config\n",
        encoding="utf-8",
    )
    seeds = seeds_from_changelog(changelog)
    assert len(seeds) == 2
    assert seeds[0].reference == "changelog:1.2.0"
    assert "bugfix" in seeds[0].tags
    assert "feature" in seeds[1].tags


def test_seeds_from_issues(tmp_path: Path) -> None:
    issues = tmp_path / "issues.json"
    issues.write_text(
        json.dumps(
            [
                {"number": 7, "title": "Fix login bug", "labels": ["bug"], "state": "open"},
                {"number": 8, "title": "Closed one", "state": "closed"},
            ]
        ),
        encoding="utf-8",
    )
    seeds = seeds_from_issues(issues)
    assert len(seeds) == 1
    assert seeds[0].reference == "issue:#7"
    assert "bug" in seeds[0].tags


def test_inspect_and_promote_document() -> None:
    document: dict[str, object] = {
        "tasks": [
            {"id": "t1", "tags": ["mined", "quality:gold"], "verify": [{}]},
            {"id": "t2", "tags": ["mined", "quality:bronze"], "allowed_globs": ["src/**"]},
        ]
    }
    report = inspect_suite_document(document)
    assert report.total == 2
    assert report.by_tier["gold"] == 1
    assert report.with_verify == 1

    promoted = promote_suite_document(document, "silver")
    tasks = promoted["tasks"]
    assert isinstance(tasks, list)
    assert len(cast("list[object]", tasks)) == 1


def test_validate_suite_against_repo(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.name", "T")
    git(repo, "config", "user.email", "t@t.local")
    (repo / "a.py").write_text("x = 1\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "base")
    base = git(repo, "rev-parse", "HEAD").stdout.strip()
    (repo / "a.py").write_text("x = 2\n", encoding="utf-8")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_a.py").write_text("def test_a():\n    assert True\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "fix")
    reference = git(repo, "rev-parse", "HEAD").stdout.strip()

    candidate = CommitCandidate(
        sha=reference,
        parent_sha=base,
        subject="fix: thing",
        body="",
        author="a",
        committed_at="2026-01-01T00:00:00Z",
        is_merge=False,
        files=(FileChange("a.py", "M", 1, 1), FileChange("tests/test_a.py", "A", 2, 0)),
    )
    suite = generate_suite((candidate,))
    validation = validate_suite(suite, repo)
    assert validation.all_valid
    assert validation.results[0].reference_changes_tests
