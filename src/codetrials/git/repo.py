"""Git repository discovery and validation."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path


class GitError(RuntimeError):
    """Raised when a Git operation cannot be completed safely."""


@dataclass(frozen=True, slots=True)
class GitRepository:
    root: Path
    base_commit: str
    dirty: bool


def discover_repository(
    path: Path,
    *,
    base_ref: str = "HEAD",
    allow_dirty: bool = False,
) -> GitRepository:
    """Resolve a repository, its base commit, and cleanliness state."""
    candidate = path.expanduser().resolve()
    if not candidate.exists():
        raise GitError(f"repository path does not exist: {candidate}")

    root_result = run_git(candidate, "rev-parse", "--show-toplevel")
    if root_result.returncode != 0:
        raise GitError(f"not a Git repository: {candidate}\n{root_result.stderr.strip()}")
    root = Path(root_result.stdout.strip()).resolve()

    status_result = run_git(root, "status", "--porcelain", "--untracked-files=normal")
    _require_success(status_result, "inspect repository status")
    dirty = bool(status_result.stdout.strip())
    if dirty and not allow_dirty:
        raise GitError(
            "repository has staged, unstaged, or untracked changes; "
            "commit/stash them or pass --allow-dirty (evaluation still uses committed content)"
        )

    commit_result = run_git(root, "rev-parse", "--verify", f"{base_ref}^{{commit}}")
    if commit_result.returncode != 0:
        raise GitError(f"could not resolve base ref {base_ref!r}: {commit_result.stderr.strip()}")

    return GitRepository(root=root, base_commit=commit_result.stdout.strip(), dirty=dirty)


def run_git(cwd: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    """Run Git without invoking a shell."""
    try:
        return subprocess.run(
            [
                "git",
                "-c",
                "core.fsmonitor=false",
                "-c",
                "core.hooksPath=/dev/null",
                "-c",
                "protocol.ext.allow=never",
                *arguments,
            ],
            cwd=cwd,
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError as error:
        raise GitError(f"could not execute Git: {error}") from error


def _require_success(result: subprocess.CompletedProcess[str], action: str) -> None:
    if result.returncode != 0:
        raise GitError(f"failed to {action}: {result.stderr.strip()}")
