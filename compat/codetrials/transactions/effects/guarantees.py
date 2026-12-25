"""Classify only the delivery guarantee proven by observed participant primitives."""

from __future__ import annotations

from codetrials.transactions.effects.schema import SideEffectContract


def classify_guarantee(
    contract: SideEffectContract,
    *,
    conformance_status: str,
) -> str:
    if conformance_status not in {"fixture_passed", "observed_passed"}:
        return "unsupported"
    primitives = set(contract.idempotency_support)
    if primitives & {
        "atomic_transaction",
        "compare_and_set",
        "transactional_inbox_outbox",
        "reservation_commit",
        "prepare_commit",
    }:
        return "exactly_once_effect"
    if primitives & {
        "idempotency_key",
        "deterministic_operation_id",
        "dedup_ledger",
    } and contract.reconciliation_support:
        return "effectively_once"
    if contract.compensation_support:
        return "compensable"
    if contract.effect_class in {"irreversible", "unknown"}:
        return "at_most_once"
    if contract.commit_support:
        return "at_least_once"
    return "best_effort"
