from __future__ import annotations

from pathlib import Path

from codetrials.git.worktree import WorktreeManager
from codetrials.schemas import VerificationConfig
from codetrials.verify import (
    VerificationEngine,
    evaluate_baseline,
    evaluate_reference,
)
from tests.git_helpers import git

_CHECK = [
    "python3",
    "-c",
    "import sys; sys.exit(0 if open('state.txt').read().strip()=='fixed' else 1)",
]


def _build_repo(path: Path) -> tuple[str, str]:
    path.mkdir()
    git(path, "init", "-b", "main")
    git(path, "config", "user.name", "T")
    git(path, "config", "user.email", "t@t.local")
    (path / ".gitignore").write_text(".codetrials/\n", encoding="utf-8")
    (path / "state.txt").write_text("broken\n", encoding="utf-8")
    git(path, "add", "-A")
    git(path, "commit", "-m", "base: broken state")
    base = git(path, "rev-parse", "HEAD").stdout.strip()
    (path / "state.txt").write_text("fixed\n", encoding="utf-8")
    git(path, "add", "-A")
    git(path, "commit", "-m", "fix: repair state")
    reference = git(path, "rev-parse", "HEAD").stdout.strip()
    return base, reference


def test_baseline_failure_expectation_is_valid(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    base, _ = _build_repo(repo)
    manager = WorktreeManager(repo)
    step = VerificationConfig(name="fixed-check", command=_CHECK, expected="fail")

    result = evaluate_baseline(
        manager=manager,
        verifier=VerificationEngine(),
        run_id="run-base-test",
        base_commit=base,
        steps=(step,),
        default_timeout_seconds=30,
    )

    assert result.evaluated
    assert result.valid
    assert result.invalid_reason is None


def test_baseline_mismatch_is_invalid(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _, reference = _build_repo(repo)
    manager = WorktreeManager(repo)
    # Expect failure, but at the reference commit the check passes -> invalid.
    step = VerificationConfig(name="fixed-check", command=_CHECK, expected="fail")

    result = evaluate_baseline(
        manager=manager,
        verifier=VerificationEngine(),
        run_id="run-mismatch-test",
        base_commit=reference,
        steps=(step,),
        default_timeout_seconds=30,
    )

    assert result.evaluated
    assert not result.valid
    assert result.invalid_reason is not None
    assert "fixed-check" in result.invalid_reason


def test_reference_solution_passes(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _, reference = _build_repo(repo)
    manager = WorktreeManager(repo)
    step = VerificationConfig(name="fixed-check", command=_CHECK, expected="pass")

    result = evaluate_reference(
        manager=manager,
        verifier=VerificationEngine(),
        run_id="run-ref-test",
        reference_ref=reference,
        steps=(step,),
        default_timeout_seconds=30,
    )

    assert result.evaluated
    assert result.all_passed
    assert result.reference_ref == reference


def test_no_baseline_steps_is_noop(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    base, _ = _build_repo(repo)
    result = evaluate_baseline(
        manager=WorktreeManager(repo),
        verifier=VerificationEngine(),
        run_id="run-empty",
        base_commit=base,
        steps=(),
        default_timeout_seconds=30,
    )
    assert not result.evaluated
    assert result.valid
