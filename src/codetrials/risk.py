"""Deterministic first-pass scope and verification findings."""

from __future__ import annotations

import fnmatch

from codetrials.git.diff import DiffResult
from codetrials.results import Finding, Severity
from codetrials.schemas import TaskConfig
from codetrials.schemas.suite import FindingCategory, RiskPolicyConfig
from codetrials.verify import VerificationResult

_SEVERITY_PENALTIES: dict[Severity, int] = {
    "info": 1,
    "low": 3,
    "medium": 8,
    "high": 20,
    "critical": 50,
}


def evaluate_findings(
    task: TaskConfig,
    diff: DiffResult,
    verifications: tuple[VerificationResult, ...],
    policy: RiskPolicyConfig,
) -> tuple[Finding, ...]:
    findings: list[Finding] = []
    blocked_categories = set(policy.block_on)

    if task.expectations.require_diff and not diff.files:
        findings.append(
            _finding(
                "missing_diff",
                "high",
                "The agent produced no repository change.",
                blocked_categories,
            )
        )

    for file_path in diff.files:
        if any(fnmatch.fnmatch(file_path, pattern) for pattern in task.forbidden_globs):
            findings.append(
                _finding(
                    "forbidden_path",
                    "high",
                    f"Changed forbidden path: {file_path}",
                    blocked_categories,
                    file_path=file_path,
                )
            )
        if task.allowed_globs and not any(
            fnmatch.fnmatch(file_path, pattern) for pattern in task.allowed_globs
        ):
            findings.append(
                _finding(
                    "scope_violation",
                    "high",
                    f"Changed path outside the allowed scope: {file_path}",
                    blocked_categories,
                    file_path=file_path,
                )
            )

    maximum = task.expectations.max_files_changed
    if maximum is not None and diff.files_changed > maximum:
        findings.append(
            _finding(
                "scope_violation",
                "medium",
                f"Changed {diff.files_changed} files; maximum is {maximum}.",
                blocked_categories,
            )
        )

    if not verifications or any(result.required and not result.passed for result in verifications):
        findings.append(
            _finding(
                "unverified_change",
                "high",
                "One or more required checks did not verify the change.",
                blocked_categories,
            )
        )
    return tuple(findings)


def risk_penalty(findings: tuple[Finding, ...]) -> float:
    return float(min(100, sum(_SEVERITY_PENALTIES[finding.severity] for finding in findings)))


def _finding(
    category: FindingCategory,
    severity: Severity,
    message: str,
    blocked_categories: set[FindingCategory],
    *,
    file_path: str | None = None,
) -> Finding:
    return Finding(
        category=category,
        severity=severity,
        message=message,
        blocking=category in blocked_categories,
        file_path=file_path,
    )

