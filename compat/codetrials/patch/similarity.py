"""Compare an agent's patch to the known-good reference patch."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PatchSimilarity:
    file_overlap: float
    shared_files: tuple[str, ...]
    files_only_agent: tuple[str, ...]
    files_only_reference: tuple[str, ...]
    agent_lines: int
    reference_lines: int
    size_ratio: float
    agent_test_files: int
    reference_test_files: int

    @property
    def review_flags(self) -> tuple[str, ...]:
        flags: list[str] = []
        if self.file_overlap < 0.5:
            flags.append("low file overlap with reference")
        if self.size_ratio > 2.0:
            flags.append("patch much larger than reference")
        if self.files_only_agent:
            flags.append("touches files the reference did not")
        if self.reference_test_files and not self.agent_test_files:
            flags.append("reference changed tests but agent did not")
        return tuple(flags)


def compare_patches(
    agent_files: Iterable[str],
    agent_lines: int,
    reference_files: Iterable[str],
    reference_lines: int,
) -> PatchSimilarity:
    """Compare changed-file sets and sizes between agent and reference patches."""
    agent_set = set(agent_files)
    reference_set = set(reference_files)
    union = agent_set | reference_set
    shared = agent_set & reference_set
    overlap = len(shared) / len(union) if union else 1.0
    size_ratio = (
        agent_lines / reference_lines
        if reference_lines
        else (0.0 if agent_lines == 0 else float("inf"))
    )
    return PatchSimilarity(
        file_overlap=round(overlap, 4),
        shared_files=tuple(sorted(shared)),
        files_only_agent=tuple(sorted(agent_set - reference_set)),
        files_only_reference=tuple(sorted(reference_set - agent_set)),
        agent_lines=agent_lines,
        reference_lines=reference_lines,
        size_ratio=round(size_ratio, 4) if size_ratio != float("inf") else size_ratio,
        agent_test_files=sum(_is_test(path) for path in agent_set),
        reference_test_files=sum(_is_test(path) for path in reference_set),
    )


def _is_test(path: str) -> bool:
    name = path.rsplit("/", 1)[-1]
    return path.startswith("tests/") or "/tests/" in path or name.startswith("test_")
