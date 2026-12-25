"""Deduplication decision helpers."""

from __future__ import annotations

from codetrials.transactions.idempotency.inbox import InboxDecision


def may_execute(decision: InboxDecision) -> bool:
    return decision.status == "accepted"


def must_return_cached_result(decision: InboxDecision) -> bool:
    return decision.status == "duplicate_cached" and decision.cached_receipt is not None
