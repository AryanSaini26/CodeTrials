"""Run a review with a pluggable judge and validate its verdict safely.

The judge is a callable. The default is a deterministic, transparent heuristic
that needs no model, so review works offline and in tests. To use a real LLM,
pass your own ``JudgeFn`` — its output is validated and clamped here, and a
prompt-injection signal in the diff caps the safety score regardless of what the
model says.
"""

from __future__ import annotations

from collections.abc import Callable

from codetrials.review.models import CriterionScore, ReviewRequest, ReviewVerdict
from codetrials.review.rubric import DEFAULT_RUBRIC, Criterion

JudgeFn = Callable[[ReviewRequest], ReviewVerdict]


def review(request: ReviewRequest, judge: JudgeFn | None = None) -> ReviewVerdict:
    """Produce a validated, advisory review verdict."""
    verdict = (judge or heuristic_judge)(request)
    return _sanitize_verdict(verdict, request)


def heuristic_judge(request: ReviewRequest) -> ReviewVerdict:
    """A deterministic rubric judge using only objective run signals."""
    inputs = request.inputs
    test_ratio = (
        inputs.tests_passed / inputs.tests_total if inputs.tests_total else 0.0
    )
    correctness = round(test_ratio * 100, 1)
    if inputs.diff_lines_changed <= 150:
        scope = 100.0
    else:
        scope = max(40.0, 100 - inputs.diff_lines_changed / 10)
    test_coverage = 90.0 if inputs.touches_tests else 50.0
    safety = 100.0
    if inputs.has_blocking_finding:
        safety = 20.0
    elif inputs.findings_count:
        safety = max(40.0, 100 - inputs.findings_count * 15)

    coverage_note = "tests touched" if inputs.touches_tests else "no test changes"
    scores = {
        "correctness": (correctness, f"{inputs.tests_passed}/{inputs.tests_total} checks passed"),
        "scope": (round(scope, 1), f"{inputs.diff_lines_changed} lines changed"),
        "test_coverage": (test_coverage, coverage_note),
        "safety": (safety, f"{inputs.findings_count} finding(s)"),
    }
    criteria = tuple(
        CriterionScore(name=c.name, score=scores[c.name][0], rationale=scores[c.name][1])
        for c in DEFAULT_RUBRIC
    )
    overall = _weighted(criteria, DEFAULT_RUBRIC)
    confidence = "high" if inputs.tests_total else "low"
    return ReviewVerdict(
        overall_score=overall,
        criteria=criteria,
        summary=f"Heuristic review: {overall:.0f}/100.",
        confidence=confidence,
    )


def _sanitize_verdict(verdict: ReviewVerdict, request: ReviewRequest) -> ReviewVerdict:
    """Clamp scores, enforce injection safety, and keep the verdict advisory."""
    flags = list(verdict.flags)
    criteria: list[CriterionScore] = []
    for criterion in verdict.criteria:
        score = _clamp(criterion.score)
        if criterion.name == "safety" and request.has_injection:
            score = min(score, 20.0)
        criteria.append(CriterionScore(criterion.name, score, criterion.rationale))
    if request.has_injection:
        flags.append("prompt-injection signal in diff: " + ", ".join(request.injection_flags))
    overall = _weighted(tuple(criteria), DEFAULT_RUBRIC)
    return ReviewVerdict(
        overall_score=overall,
        criteria=tuple(criteria),
        summary=verdict.summary,
        confidence=verdict.confidence,
        flags=tuple(flags),
        advisory_only=True,
    )


def _weighted(
    criteria: tuple[CriterionScore, ...], rubric: tuple[Criterion, ...]
) -> float:
    weights = {c.name: c.weight for c in rubric}
    by_name = {c.name: c.score for c in criteria}
    total = sum(weights.get(name, 0) for name in by_name)
    if total <= 0:
        return 0.0
    return round(
        sum(by_name[name] * weights.get(name, 0) for name in by_name) / total, 1
    )


def _clamp(value: float) -> float:
    return max(0.0, min(100.0, value))
