"""Data contracts for safe LLM-as-judge review."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class ReviewInputs:
    """Objective signals about a run, used by the heuristic judge and the prompt."""

    task_prompt: str
    diff_text: str
    tests_passed: int
    tests_total: int
    findings_count: int
    has_blocking_finding: bool
    diff_lines_changed: int
    touches_tests: bool


@dataclass(frozen=True, slots=True)
class ReviewRequest:
    """A sanitized, injection-fenced request handed to a judge."""

    task_prompt: str
    fenced_diff: str
    inputs: ReviewInputs
    injection_flags: tuple[str, ...] = field(default_factory=tuple)

    @property
    def has_injection(self) -> bool:
        return bool(self.injection_flags)


@dataclass(frozen=True, slots=True)
class CriterionScore:
    name: str
    score: float  # 0-100
    rationale: str


@dataclass(frozen=True, slots=True)
class ReviewVerdict:
    overall_score: float
    criteria: tuple[CriterionScore, ...]
    summary: str
    confidence: str
    flags: tuple[str, ...] = field(default_factory=tuple)
    advisory_only: bool = True
