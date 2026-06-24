"""Extract the set of changed files from a PR diff or the local repository."""

from __future__ import annotations

from pathlib import Path

from codetrials.git.repo import GitError, run_git


def changed_files_from_diff(diff_text: str) -> tuple[str, ...]:
    """Parse changed file paths from a unified diff or a plain name list.

    Handles ``+++ b/path`` headers from ``git diff`` and bare one-path-per-line
    output from ``git diff --name-only``.
    """
    files: list[str] = []
    seen: set[str] = set()
    has_diff_headers = "+++ " in diff_text or "diff --git" in diff_text
    for line in diff_text.splitlines():
        path: str | None = None
        if line.startswith("+++ "):
            path = _strip_prefix(line[4:].strip())
        elif not has_diff_headers and line.strip() and not line.startswith(("-", "+")):
            path = line.strip()
        if path and path != "/dev/null" and path not in seen:
            seen.add(path)
            files.append(path)
    return tuple(files)


def changed_files_from_git(repo_root: Path, base: str, head: str = "HEAD") -> tuple[str, ...]:
    """Return files changed between ``base`` and ``head`` using git."""
    try:
        result = run_git(repo_root, "diff", "--name-only", f"{base}..{head}")
    except GitError as error:
        raise GitError(f"cannot diff {base}..{head}: {error}") from error
    return tuple(line.strip() for line in result.stdout.splitlines() if line.strip())


def diff_text_from_git(repo_root: Path, base: str, head: str = "HEAD") -> str:
    """Return the unified diff between ``base`` and ``head``."""
    result = run_git(repo_root, "diff", f"{base}..{head}")
    return result.stdout


def _strip_prefix(path: str) -> str:
    for prefix in ("a/", "b/"):
        if path.startswith(prefix):
            return path[len(prefix) :]
    return path
