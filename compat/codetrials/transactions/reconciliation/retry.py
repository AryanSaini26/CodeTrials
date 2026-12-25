"""Retry authorization after reconciliation."""

from codetrials.transactions.reconciliation.outcomes import ReconciliationDecision


def require_safe_retry(decision: ReconciliationDecision) -> None:
    if not decision.retry_allowed:
        raise ValueError(
            "unsafe retry blocked until outcome is definitely not applied or deduplicated"
        )

