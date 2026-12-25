"""Reference validation: confirm the known-good commit satisfies the checks.

When a task carries a `reference_ref` (for example, the human commit that fixed a
mined bug), running the task's verification steps at that commit confirms the
checks themselves are sound: a credible task is one the reference solution
passes.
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
class ReferenceEvaluation:
    evaluated: bool
    all_passed: bool
    reference_ref: str | None
    checks: tuple[VerificationResult, ...]


def evaluate_reference(
    *,
    manager: WorktreeManager,
    verifier: VerificationEngine,
    sandbox: Sandbox | None = None,
    run_id: str,
    reference_ref: str | None,
    steps: tuple[VerificationConfig, ...],
    default_timeout_seconds: int,
) -> ReferenceEvaluation:
    """Run the verification steps at the reference commit, if one is configured."""
    if reference_ref is None or not steps:
        return ReferenceEvaluation(
            evaluated=False, all_passed=False, reference_ref=reference_ref, checks=()
        )
    worktree_id = f"{run_id}-reference"
    worktree = manager.create(worktree_id, reference_ref)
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
    return ReferenceEvaluation(
        evaluated=True,
        all_passed=all(check.meets_expectation for check in checks),
        reference_ref=reference_ref,
        checks=checks,
    )
