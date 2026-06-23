"""Transparent normalized CodeTrials scoring formula."""

from __future__ import annotations

from codetrials.git.diff import DiffResult
from codetrials.results import Finding, Grade, ScoreBreakdown
from codetrials.risk import risk_penalty
from codetrials.schemas import TaskConfig
from codetrials.verify import VerificationResult


def calculate_score(
    *,
    task: TaskConfig,
    verifications: tuple[VerificationResult, ...],
    diff: DiffResult,
    findings: tuple[Finding, ...],
    duration_ms: int,
    timeout_seconds: int,
    artifacts_complete: bool,
) -> ScoreBreakdown:
    verification = _verification_score(verifications)
    task_score = _task_expectation_score(task, diff)
    scope_findings = {"forbidden_path", "scope_violation"}
    scope = 0.0 if any(f.category in scope_findings for f in findings) else 1.0
    time_ratio = min(1.0, duration_ms / (timeout_seconds * 1000))
    efficiency = max(0.0, 1.0 - (0.7 * time_ratio))
    artifact = 1.0 if artifacts_complete else 0.0
    penalty = risk_penalty(findings)
    raw = 100 * (
        (0.55 * verification)
        + (0.20 * task_score)
        + (0.10 * scope)
        + (0.10 * efficiency)
        + (0.05 * artifact)
    )
    final = round(max(0.0, min(100.0, raw - penalty)), 2)
    blocking = any(finding.blocking for finding in findings)
    return ScoreBreakdown(
        verification_score=round(verification, 4),
        task_score=round(task_score, 4),
        scope_score=round(scope, 4),
        efficiency_score=round(efficiency, 4),
        artifact_score=artifact,
        risk_penalty=penalty,
        final_score=final,
        grade=_grade(final, blocking),
    )


def _verification_score(results: tuple[VerificationResult, ...]) -> float:
    total_weight = sum(result.weight for result in results)
    if total_weight == 0:
        return 0.0
    passed_weight = sum(result.weight for result in results if result.meets_expectation)
    return passed_weight / total_weight


def _task_expectation_score(task: TaskConfig, diff: DiffResult) -> float:
    expectations: list[bool] = []
    if task.expectations.require_diff:
        expectations.append(bool(diff.files))
    if task.expectations.max_files_changed is not None:
        expectations.append(diff.files_changed <= task.expectations.max_files_changed)
    if not expectations:
        return 1.0
    return sum(expectations) / len(expectations)


def _grade(score: float, blocking: bool) -> Grade:
    if blocking or score < 50:
        return "F"
    if score < 65:
        return "D"
    if score < 80:
        return "C"
    if score < 90:
        return "B"
    return "A"
