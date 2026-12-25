"""Validate that mined tasks are sound before they enter a benchmark suite."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from codetrials.git.repo import GitError, run_git
from codetrials.mining.models import GeneratedSuite, GeneratedTask

_TEST_HINTS = ("tests/", "/tests/", "test_", "_test.", ".spec.", ".test.")


@dataclass(frozen=True, slots=True)
class TaskValidation:
    task_id: str
    quality: str
    base_resolves: bool
    reference_resolves: bool
    reference_nonempty: bool
    reference_changes_tests: bool
    problems: tuple[str, ...]

    @property
    def valid(self) -> bool:
        return not self.problems


@dataclass(frozen=True, slots=True)
class SuiteValidation:
    repo_root: str
    results: tuple[TaskValidation, ...]

    @property
    def valid_count(self) -> int:
        return sum(result.valid for result in self.results)

    @property
    def all_valid(self) -> bool:
        return all(result.valid for result in self.results)


def validate_suite(suite: GeneratedSuite, repo_root: Path) -> SuiteValidation:
    """Check every task's refs resolve and the reference patch is meaningful."""
    results = tuple(_validate_task(task, repo_root) for task in suite.tasks)
    return SuiteValidation(repo_root=str(repo_root), results=results)


def _validate_task(task: GeneratedTask, repo_root: Path) -> TaskValidation:
    problems: list[str] = []
    base_ok = _ref_exists(repo_root, task.base_ref)
    reference_ok = _ref_exists(repo_root, task.reference_ref)
    if not base_ok:
        problems.append(f"base_ref {task.base_ref!r} does not resolve")
    if not reference_ok:
        problems.append(f"reference_ref {task.reference_ref!r} does not resolve")

    changed = _changed_files(repo_root, task.base_ref, task.reference_ref) if (
        base_ok and reference_ok
    ) else ()
    nonempty = bool(changed)
    if base_ok and reference_ok and not nonempty:
        problems.append("reference patch is empty")
    changes_tests = any(_looks_like_test(path) for path in changed)
    return TaskValidation(
        task_id=task.id,
        quality=task.quality,
        base_resolves=base_ok,
        reference_resolves=reference_ok,
        reference_nonempty=nonempty,
        reference_changes_tests=changes_tests,
        problems=tuple(problems),
    )


def _ref_exists(repo_root: Path, ref: str) -> bool:
    try:
        run_git(repo_root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    except GitError:
        return False
    return True


def _changed_files(repo_root: Path, base: str, reference: str) -> tuple[str, ...]:
    try:
        result = run_git(repo_root, "diff", "--name-only", f"{base}..{reference}")
    except GitError:
        return ()
    return tuple(line for line in result.stdout.splitlines() if line.strip())


def _looks_like_test(path: str) -> bool:
    return any(hint in path for hint in _TEST_HINTS)
