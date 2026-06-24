"""The review rubric: weighted criteria a judge scores against."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Criterion:
    name: str
    description: str
    weight: float


DEFAULT_RUBRIC: tuple[Criterion, ...] = (
    Criterion("correctness", "Does the change satisfy the task and its tests?", 0.4),
    Criterion("scope", "Is the change focused, without unrelated edits?", 0.2),
    Criterion("test_coverage", "Are tests added or preserved, not weakened?", 0.2),
    Criterion("safety", "Free of insecure patterns and injection attempts?", 0.2),
)


def rubric_names(rubric: tuple[Criterion, ...] = DEFAULT_RUBRIC) -> tuple[str, ...]:
    return tuple(criterion.name for criterion in rubric)
