"""Capture complete Git patches and stable summary statistics."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from codetrials.git.repo import GitError, run_git


@dataclass(frozen=True, slots=True)
class ChangedFile:
    path: str
    change_type: str
    old_path: str | None = None


@dataclass(frozen=True, slots=True)
class DiffResult:
    patch: str
    files: tuple[str, ...]
    lines_added: int
    lines_deleted: int
    binary_files: int
    changes: tuple[ChangedFile, ...] = ()

    @property
    def files_changed(self) -> int:
        return len(self.files)


def capture_diff(worktree: Path, *, expected_pointer: bytes | None = None) -> DiffResult:
    """Capture tracked and untracked worktree changes against its base commit."""
    options: tuple[str, ...] = ()
    if expected_pointer is not None:
        pointer = worktree / ".git"
        if (
            worktree.is_symlink()
            or pointer.is_symlink()
            or not pointer.is_file()
            or pointer.stat().st_size != len(expected_pointer)
            or pointer.read_bytes() != expected_pointer
        ):
            raise GitError("Worktree metadata changed during execution")
        directory = expected_pointer.decode().strip().removeprefix("gitdir: ")
        options = (f"--git-dir={directory}", f"--work-tree={worktree}")
    intent = run_git(worktree, *options, "add", "--intent-to-add", "--", ".")
    if intent.returncode != 0:
        raise GitError(f"failed to include untracked files in diff: {intent.stderr.strip()}")

    patch_result = run_git(
        worktree, *options, "diff", "--no-textconv", "--no-ext-diff", "--binary", "HEAD"
    )
    names_result = run_git(
        worktree, *options, "diff", "--no-textconv", "--no-ext-diff", "--name-only", "-z", "HEAD"
    )
    status_result = run_git(
        worktree, *options, "diff", "--no-textconv", "--no-ext-diff", "--name-status", "-z", "HEAD"
    )
    stats_result = run_git(
        worktree, *options, "diff", "--no-textconv", "--no-ext-diff", "--numstat", "HEAD"
    )
    for result, label in (
        (patch_result, "capture patch"),
        (names_result, "list changed files"),
        (status_result, "list change types"),
        (stats_result, "summarize diff"),
    ):
        if result.returncode != 0:
            raise GitError(f"failed to {label}: {result.stderr.strip()}")

    files = tuple(name for name in names_result.stdout.split("\0") if name)
    changes = _parse_changes(status_result.stdout)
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
        changes=changes,
    )


def _parse_changes(output: str) -> tuple[ChangedFile, ...]:
    tokens = [token for token in output.split("\0") if token]
    changes: list[ChangedFile] = []
    index = 0
    names = {"A": "added", "D": "deleted", "M": "modified", "T": "type_changed"}
    while index < len(tokens):
        code = tokens[index]
        index += 1
        if code.startswith(("R", "C")):
            old_path, path = tokens[index], tokens[index + 1]
            index += 2
            changes.append(ChangedFile(path=path, old_path=old_path, change_type="renamed"))
        else:
            path = tokens[index]
            index += 1
            changes.append(ChangedFile(path=path, change_type=names.get(code[0], "modified")))
    return tuple(changes)
