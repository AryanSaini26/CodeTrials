"""Data model for registered benchmark suites."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class BenchmarkEntry:
    """A named, versioned reference to a benchmark suite file."""

    name: str
    version: str
    description: str
    tags: tuple[str, ...]
    suite_path: str
    task_count: int
    registered_at: str

    @property
    def ref(self) -> str:
        return f"{self.name}@{self.version}"
