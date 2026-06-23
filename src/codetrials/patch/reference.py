"""Compute the reference (human) patch's changed files and line counts."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from codetrials.git.repo import GitError, run_git


@dataclass(frozen=True, slots=True)
class ChangeStats:
    files: frozenset[str]
    lines_added: int
    lines_deleted: int

    @property
    def total_lines(self) -> int:
        return self.lines_added + self.lines_deleted


def reference_change(repo_root: Path, base_commit: str, reference_ref: str) -> ChangeStats:
    """Return the files and line counts changed between base and reference."""
    numstat = run_git(repo_root, "diff", "--numstat", base_commit, reference_ref)
    if numstat.returncode != 0:
        raise GitError(
            f"failed to diff {base_commit[:8]}..{reference_ref}: {numstat.stderr.strip()}"
        )
    files: set[str] = set()
    added = 0
    deleted = 0
    for line in numstat.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        add_raw, del_raw, path = parts[0], parts[1], parts[-1]
        files.add(path)
        if add_raw != "-":
            added += int(add_raw)
        if del_raw != "-":
            deleted += int(del_raw)
    return ChangeStats(files=frozenset(files), lines_added=added, lines_deleted=deleted)
