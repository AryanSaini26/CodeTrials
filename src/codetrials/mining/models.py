"""Data models for Git history task mining."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class FileChange:
    """A single file touched by a candidate commit."""

    path: str
    change_type: str
    lines_added: int
    lines_deleted: int
    binary: bool = False

    @property
    def is_test(self) -> bool:
        name = self.path.rsplit("/", 1)[-1]
        return (
            self.path.startswith("tests/")
            or "/tests/" in self.path
            or name.startswith("test_")
            or name.endswith(("_test.py", ".test.ts", ".test.js", ".spec.ts", ".spec.js"))
        )


@dataclass(frozen=True, slots=True)
class CommitCandidate:
    """A scored historical commit considered for task generation."""

    sha: str
    parent_sha: str | None
    subject: str
    body: str
    author: str
    committed_at: str
    is_merge: bool
    files: tuple[FileChange, ...]
    score: float = 0.0
    reasons: tuple[str, ...] = ()
    rejected: bool = False
    rejection_reason: str | None = None

    @property
    def files_changed(self) -> int:
        return len(self.files)

    @property
    def lines_changed(self) -> int:
        return sum(change.lines_added + change.lines_deleted for change in self.files)

    @property
    def touches_tests(self) -> bool:
        return any(change.is_test for change in self.files)

    @property
    def touches_source(self) -> bool:
        return any(not change.is_test and not change.binary for change in self.files)

    @property
    def has_binary(self) -> bool:
        return any(change.binary for change in self.files)


@dataclass(frozen=True, slots=True)
class GeneratedTask:
    """A candidate benchmark task inferred from a commit."""

    id: str
    title: str
    prompt: str
    base_ref: str
    reference_ref: str
    tags: tuple[str, ...]
    allowed_globs: tuple[str, ...]
    source_subject: str
    score: float
    quality: str = "bronze"
    quality_reasons: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class GeneratedSuite:
    """A full suite generated from mined commits."""

    name: str
    repo_path: str
    tasks: tuple[GeneratedTask, ...] = field(default_factory=tuple)
    skipped: tuple[CommitCandidate, ...] = field(default_factory=tuple)
