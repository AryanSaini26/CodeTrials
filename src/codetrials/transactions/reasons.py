"""Stable v4.9 transaction reason-code registry."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TransactionReason:
    code: str
    category: str
    summary: str


REASONS: tuple[TransactionReason, ...] = (
    TransactionReason("TRANSACTION_INTENT_INVALID", "intent", "Transaction Intent is invalid."),
    TransactionReason("TRANSACTION_PLAN_INVALID", "plan", "Transaction Plan is invalid."),
    TransactionReason(
        "TRANSACTION_PLAN_CHANGED_AFTER_APPROVAL",
        "plan",
        "Plan changed after approval; approval and permits are invalid.",
    ),
    TransactionReason(
        "TRANSACTION_PARTICIPANT_UNAVAILABLE", "participant", "Participant is unavailable."
    ),
    TransactionReason(
        "TRANSACTION_CAPABILITY_UNSUPPORTED",
        "participant",
        "Participant does not prove the requested capability.",
    ),
    TransactionReason(
        "TRANSACTION_PRECONDITION_FAILED", "resource", "Resource precondition failed."
    ),
    TransactionReason("TRANSACTION_RESERVATION_FAILED", "resource", "Reservation failed."),
    TransactionReason("TRANSACTION_LEASE_EXPIRED", "resource", "Lease expired."),
    TransactionReason(
        "TRANSACTION_FENCING_TOKEN_STALE", "resource", "Coordinator fencing token is stale."
    ),
    TransactionReason("TRANSACTION_PREPARE_FAILED", "execution", "Participant prepare failed."),
    TransactionReason("TRANSACTION_COMMIT_FAILED", "execution", "Participant commit failed."),
    TransactionReason(
        "TRANSACTION_EFFECT_OUTCOME_UNKNOWN",
        "reconciliation",
        "Effect may have occurred and must be reconciled before retry.",
    ),
    TransactionReason(
        "TRANSACTION_DUPLICATE_EFFECT_PREVENTED",
        "idempotency",
        "A duplicate effect was prevented.",
    ),
    TransactionReason(
        "TRANSACTION_COMPENSATION_UNAVAILABLE",
        "compensation",
        "No approved compensation is available.",
    ),
    TransactionReason(
        "TRANSACTION_COMPENSATION_FAILED", "compensation", "Compensation failed."
    ),
    TransactionReason(
        "TRANSACTION_INVARIANT_VIOLATED", "policy", "A transaction invariant was violated."
    ),
    TransactionReason("TRANSACTION_APPROVAL_MISSING", "approval", "Required approval is missing."),
    TransactionReason(
        "TRANSACTION_IRREVERSIBLE_BOUNDARY_REACHED",
        "approval",
        "An irreversible boundary requires scoped human approval.",
    ),
    TransactionReason(
        "TRANSACTION_MANUAL_RECOVERY_REQUIRED",
        "recovery",
        "A recovery operator must resolve the transaction.",
    ),
)


def all_reason_codes() -> tuple[str, ...]:
    return tuple(reason.code for reason in REASONS)


def reason_registry() -> tuple[dict[str, str], ...]:
    return tuple(
        {"code": item.code, "category": item.category, "summary": item.summary}
        for item in REASONS
    )
