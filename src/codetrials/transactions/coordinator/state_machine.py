"""Transaction finalization rules from participant commit evidence."""

from __future__ import annotations

from codetrials.transactions.coordinator.commit import detect_partial_commit
from codetrials.transactions.coordinator.protocol import CommitResult
from codetrials.transactions.plans.schema import TransactionPlan


def finalize_transaction(
    plan: TransactionPlan,
    results: dict[str, CommitResult],
) -> tuple[str, tuple[str, ...]]:
    statuses = {result.status for result in results.values()}
    if statuses & {"failed_after_possible_effect", "outcome_unknown"}:
        return "outcome_uncertain", ("TRANSACTION_EFFECT_OUTCOME_UNKNOWN",)
    if detect_partial_commit(plan, results):
        return "manual_recovery_required", (
            "TRANSACTION_PARTIAL_COMMIT_DETECTED",
            "TRANSACTION_MANUAL_RECOVERY_REQUIRED",
        )
    if len(results) == len(plan.steps) and statuses == {"committed"}:
        return "committed", ("TRANSACTION_COMMITTED",)
    if statuses == {"failed_before_effect"} or not results:
        return "aborted", ("TRANSACTION_COMMIT_FAILED",)
    return "manual_recovery_required", ("TRANSACTION_MANUAL_RECOVERY_REQUIRED",)
