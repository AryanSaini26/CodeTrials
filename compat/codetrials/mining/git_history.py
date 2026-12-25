"""Scan Git history and score commits as benchmark task candidates."""

from __future__ import annotations

import re
from pathlib import Path

from codetrials.git.repo import GitError, run_git
from codetrials.mining.models import CommitCandidate, FileChange

_UNIT_RECORD = "\x1e"
_UNIT_FIELD = "\x1f"
_LOG_FORMAT = _UNIT_FIELD.join(("%H", "%P", "%an", "%cI", "%s", "%b")) + _UNIT_RECORD

_SINCE_PATTERN = re.compile(r"^(\d+)\s*([hdwmy])$")
_RANGE_PATTERN = re.compile(r"^[^\s]+\.\.[^\s]+$")
_SINCE_UNITS = {
    "h": "hours",
    "d": "days",
    "w": "weeks",
    "m": "months",
    "y": "years",
}
KEYWORD_TAGS: tuple[tuple[str, str], ...] = (
    ("regression", "regression"),
    ("bug", "bugfix"),
    ("fix", "bugfix"),
    ("refactor", "refactor"),
    ("perf", "performance"),
    ("test", "test"),
)
_DEPENDENCY_NAMES = frozenset(
    {
        "package.json",
        "package-lock.json",
        "pnpm-lock.yaml",
        "yarn.lock",
        "requirements.txt",
        "pyproject.toml",
        "poetry.lock",
        "uv.lock",
        "Cargo.toml",
        "Cargo.lock",
        "go.mod",
        "go.sum",
    }
)
_GENERATED_HINTS = ("dist/", "build/", "node_modules/", ".min.", "generated/", "vendor/")
_MAX_FILES = 8
_MAX_FILES_HARD = 20
_MAX_LINES = 300
_MAX_LINES_HARD = 2000


class GitHistoryError(GitError):
    """Raised when commit history cannot be mined."""


def parse_since(value: str) -> str:
    """Translate a compact duration like ``90d`` into a Git ``--since`` value."""
    match = _SINCE_PATTERN.match(value.strip().lower())
    if match is None:
        raise GitHistoryError(
            f"invalid --since value {value!r}; use forms like 90d, 12h, 3w, 6m, 1y"
        )
    amount, unit = match.groups()
    return f"{amount} {_SINCE_UNITS[unit]} ago"


def parse_commit_range(value: str) -> str:
    """Validate a ``A..B`` commit range expression."""
    candidate = value.strip()
    if not _RANGE_PATTERN.match(candidate):
        raise GitHistoryError(
            f"invalid commit range {value!r}; expected the form main~50..main"
        )
    return candidate


def mine_commits(
    repo_root: Path,
    *,
    since: str | None = None,
    commit_range: str | None = None,
    limit: int = 20,
) -> tuple[CommitCandidate, ...]:
    """Return scored commit candidates, best first."""
    if since is None and commit_range is None:
        raise GitHistoryError("provide either a since window or a commit range")
    arguments = ["log", f"--format={_LOG_FORMAT}", "--no-color"]
    if commit_range is not None:
        arguments.append(parse_commit_range(commit_range))
    if since is not None:
        arguments.append(f"--since={parse_since(since)}")
    result = run_git(repo_root, *arguments)
    if result.returncode != 0:
        raise GitHistoryError(f"failed to read commit history: {result.stderr.strip()}")

    candidates: list[CommitCandidate] = []
    for record in result.stdout.split(_UNIT_RECORD):
        cleaned = record.strip("\n")
        if not cleaned.strip():
            continue
        candidate = _build_candidate(repo_root, cleaned)
        if candidate is not None:
            candidates.append(_score(candidate))
    accepted = [item for item in candidates if not item.rejected]
    accepted.sort(key=lambda item: (-item.score, item.committed_at))
    return tuple(accepted[:limit])


def _build_candidate(repo_root: Path, record: str) -> CommitCandidate | None:
    fields = record.split(_UNIT_FIELD)
    if len(fields) < 6:
        return None
    sha, parents, author, committed_at, subject, body = fields[:6]
    parent_list = [parent for parent in parents.split() if parent]
    is_merge = len(parent_list) > 1
    files = _commit_files(repo_root, sha)
    return CommitCandidate(
        sha=sha,
        parent_sha=parent_list[0] if parent_list else None,
        subject=subject.strip(),
        body=body.strip(),
        author=author.strip(),
        committed_at=committed_at.strip(),
        is_merge=is_merge,
        files=files,
    )


def _commit_files(repo_root: Path, sha: str) -> tuple[FileChange, ...]:
    numstat = run_git(repo_root, "show", "--numstat", "--format=", "--no-color", sha)
    status = run_git(repo_root, "show", "--name-status", "--format=", "--no-color", sha)
    if numstat.returncode != 0 or status.returncode != 0:
        raise GitHistoryError(f"failed to inspect commit {sha[:8]}")
    change_types = _parse_change_types(status.stdout)
    changes: list[FileChange] = []
    for line in numstat.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        added_raw, deleted_raw, path = parts[0], parts[1], parts[-1]
        binary = added_raw == "-" or deleted_raw == "-"
        changes.append(
            FileChange(
                path=path,
                change_type=change_types.get(path, "modified"),
                lines_added=0 if binary else int(added_raw),
                lines_deleted=0 if binary else int(deleted_raw),
                binary=binary,
            )
        )
    return tuple(changes)


def _parse_change_types(output: str) -> dict[str, str]:
    names = {"A": "added", "D": "deleted", "M": "modified", "T": "type_changed"}
    mapping: dict[str, str] = {}
    for line in output.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        code = parts[0][:1]
        path = parts[-1]
        mapping[path] = names.get(code, "modified")
    return mapping


def _score(candidate: CommitCandidate) -> CommitCandidate:
    rejection = _rejection_reason(candidate)
    if rejection is not None:
        return _replace(candidate, rejected=True, rejection_reason=rejection, score=0.0)

    score = 1.0
    reasons: list[str] = []
    text = f"{candidate.subject}\n{candidate.body}".lower()
    matched_keywords = sorted(
        {tag for keyword, tag in KEYWORD_TAGS if keyword in text}
    )
    if matched_keywords:
        score += 2.0
        reasons.append(f"keywords: {', '.join(matched_keywords)}")
    if candidate.files_changed <= _MAX_FILES:
        score += 1.0
        reasons.append("focused file set")
    if candidate.lines_changed <= _MAX_LINES:
        score += 1.0
        reasons.append("small change")
    if candidate.touches_source:
        score += 1.0
        reasons.append("touches source")
    if candidate.touches_tests:
        score += 1.5
        reasons.append("touches tests")
    if not candidate.has_binary:
        score += 0.5
    return _replace(candidate, score=round(score, 2), reasons=tuple(reasons))


def _rejection_reason(candidate: CommitCandidate) -> str | None:
    if candidate.is_merge:
        return "merge commit"
    if not candidate.files:
        return "no files changed"
    if candidate.has_binary:
        return "binary assets changed"
    if candidate.files_changed > _MAX_FILES_HARD:
        return f"too many files changed ({candidate.files_changed})"
    if candidate.lines_changed > _MAX_LINES_HARD:
        return f"change too large ({candidate.lines_changed} lines)"
    if _is_dependency_only(candidate):
        return "dependency-only update"
    if _is_generated_only(candidate):
        return "generated files only"
    if not candidate.touches_source:
        return "no source change to infer a prompt"
    return None


def _is_dependency_only(candidate: CommitCandidate) -> bool:
    return all(
        Path(change.path).name in _DEPENDENCY_NAMES for change in candidate.files
    )


def _is_generated_only(candidate: CommitCandidate) -> bool:
    return all(
        any(hint in change.path for hint in _GENERATED_HINTS)
        for change in candidate.files
    )


def _replace(candidate: CommitCandidate, **changes: object) -> CommitCandidate:
    from dataclasses import replace

    return replace(candidate, **changes)  # type: ignore[arg-type]
