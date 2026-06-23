from __future__ import annotations

from pathlib import Path

from codetrials.patch import compare_patches, reference_change, text_similarity
from tests.git_helpers import git


def test_identical_patches_have_full_overlap() -> None:
    sim = compare_patches(["src/a.py", "tests/test_a.py"], 10, ["src/a.py", "tests/test_a.py"], 10)
    assert sim.file_overlap == 1.0
    assert sim.size_ratio == 1.0
    assert sim.review_flags == ()


def test_divergent_patches_are_flagged() -> None:
    sim = compare_patches(["src/x.py", "src/y.py", "src/z.py"], 400, ["src/a.py"], 20)
    assert sim.file_overlap == 0.0
    assert sim.size_ratio == 20.0
    assert "low file overlap with reference" in sim.review_flags
    assert "patch much larger than reference" in sim.review_flags


def test_missing_test_change_flagged() -> None:
    sim = compare_patches(["src/a.py"], 10, ["src/a.py", "tests/test_a.py"], 12)
    assert sim.reference_test_files == 1
    assert sim.agent_test_files == 0
    assert "reference changed tests but agent did not" in sim.review_flags


def test_text_similarity() -> None:
    assert text_similarity("", "") == 1.0
    assert text_similarity("abc", "") == 0.0
    assert text_similarity("hello world", "hello world") == 1.0
    assert 0.0 < text_similarity("hello world", "hello there") < 1.0


def test_reference_change_reads_git(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.name", "T")
    git(repo, "config", "user.email", "t@t.local")
    (repo / "a.py").write_text("x = 1\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "base")
    base = git(repo, "rev-parse", "HEAD").stdout.strip()
    (repo / "a.py").write_text("x = 2\ny = 3\n", encoding="utf-8")
    (repo / "b.py").write_text("z = 4\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "fix")
    reference = git(repo, "rev-parse", "HEAD").stdout.strip()

    stats = reference_change(repo, base, reference)
    assert stats.files == frozenset({"a.py", "b.py"})
    assert stats.lines_added >= 2
