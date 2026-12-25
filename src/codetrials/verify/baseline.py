"""Baseline validation for mined and reference-backed tasks.

Agents must not get credit for tasks that already passed before they made any
change. A baseline check runs the task's `baseline_verify` steps at the
pre-change commit and confirms each one meets its declared expectation
(typically ``expected: fail``). If a baseline expectation is not met the task is
considered invalid and its results should not be trusted.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from codetrials.sandbox.base import Sandbox

from codetrials.git.worktree import WorktreeManager
from codetrials.schemas import VerificationConfig
from codetrials.verify.engine import VerificationEngine, VerificationResult


@dataclass(frozen=True, slots=True)
class BaselineEvaluation:
    evaluated: bool
    valid: bool
    invalid_reason: str | None
    checks: tuple[VerificationResult, ...]


def evaluate_baseline(
    *,
    manager: WorktreeManager,
    verifier: VerificationEngine,
    sandbox: Sandbox | None = None,
    run_id: str,
    base_commit: str,
    steps: tuple[VerificationConfig, ...],
    default_timeout_seconds: int,
) -> BaselineEvaluation:
    """Run baseline checks in an isolated worktree at the pre-change commit."""
    if not steps:
        return BaselineEvaluation(evaluated=False, valid=True, invalid_reason=None, checks=())
    worktree_id = f"{run_id}-baseline"
    worktree = manager.create(worktree_id, base_commit)
    try:
        if sandbox is not None:
            verifier = VerificationEngine(sandbox.command_runner(worktree))
        checks = verifier.run(
            steps,
            cwd=worktree,
            default_timeout_seconds=default_timeout_seconds,
        )
    finally:
        manager.cleanup(worktree_id)
    unmet = [check for check in checks if not check.meets_expectation]
    valid = not unmet
    reason = (
        None
        if valid
        else "baseline expectation not met: " + ", ".join(check.name for check in unmet)
    )
    return BaselineEvaluation(
        evaluated=True,
        valid=valid,
        invalid_reason=reason,
        checks=checks,
    )
