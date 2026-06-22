"""Capture complete Git patches and stable summary statistics."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from codetrials.git.repo import GitError, run_git


@dataclass(frozen=True, slots=True)
class DiffResult:
    patch: str
    files: tuple[str, ...]
    lines_added: int
    lines_deleted: int
    binary_files: int

    @property
    def files_changed(self) -> int:
        return len(self.files)


def capture_diff(worktree: Path) -> DiffResult:
    """Capture tracked and untracked worktree changes against its base commit."""
    intent = run_git(worktree, "add", "--intent-to-add", "--", ".")
    if intent.returncode != 0:
        raise GitError(f"failed to include untracked files in diff: {intent.stderr.strip()}")

    patch_result = run_git(worktree, "diff", "--binary", "--no-ext-diff", "HEAD")
    names_result = run_git(worktree, "diff", "--name-only", "-z", "HEAD")
    stats_result = run_git(worktree, "diff", "--numstat", "HEAD")
    for result, label in (
        (patch_result, "capture patch"),
        (names_result, "list changed files"),
        (stats_result, "summarize diff"),
    ):
        if result.returncode != 0:
            raise GitError(f"failed to {label}: {result.stderr.strip()}")

    files = tuple(name for name in names_result.stdout.split("\0") if name)
    additions = 0
    deletions = 0
    binaries = 0
    for line in stats_result.stdout.splitlines():
        added, deleted, _path = line.split("\t", maxsplit=2)
        if added == "-" or deleted == "-":
            binaries += 1
        else:
            additions += int(added)
            deletions += int(deleted)

    return DiffResult(
        patch=patch_result.stdout,
        files=files,
        lines_added=additions,
        lines_deleted=deletions,
        binary_files=binaries,
    )

