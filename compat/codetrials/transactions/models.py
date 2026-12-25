"""Shared v4.9 transaction foundation models and state machines."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Literal

SCHEMA_VERSION = "4.9"

TransactionProfile = Literal[
    "fixture",
    "local-native",
    "temporal",
    "restate",
    "dbos",
    "enterprise-gateway",
    "multi-agent",
    "public-sample",
    "production-disabled-by-default",
]


class TransactionState(StrEnum):
    DRAFT = "draft"
    PLANNING = "planning"
    VALIDATION_FAILED = "validation_failed"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    RESERVING = "reserving"
    PREPARED = "prepared"
    COMMITTING = "committing"
    COMMITTED = "committed"
    COMMITTED_WITH_WARNINGS = "committed_with_warnings"
    ABORTING = "aborting"
    ABORTED = "aborted"
    COMPENSATING = "compensating"
    COMPENSATED = "compensated"
    COMPENSATION_PARTIAL = "compensation_partial"
    RECONCILING = "reconciling"
    OUTCOME_UNCERTAIN = "outcome_uncertain"
    MANUAL_RECOVERY_REQUIRED = "manual_recovery_required"
    EXPIRED = "expired"
    SUPERSEDED = "superseded"


class StepState(StrEnum):
    PROPOSED = "proposed"
    VALIDATED = "validated"
    BLOCKED = "blocked"
    AWAITING_APPROVAL = "awaiting_approval"
    RESERVED = "reserved"
    PREPARED = "prepared"
    EXECUTING = "executing"
    COMMITTED = "committed"
    FAILED_BEFORE_EFFECT = "failed_before_effect"
    FAILED_AFTER_POSSIBLE_EFFECT = "failed_after_possible_effect"
    OUTCOME_UNKNOWN = "outcome_unknown"
    COMPENSATING = "compensating"
    COMPENSATED = "compensated"
    COMPENSATION_FAILED = "compensation_failed"
    SKIPPED = "skipped"
    MANUALLY_RESOLVED = "manually_resolved"


_TRANSACTION_TRANSITIONS: dict[TransactionState, frozenset[TransactionState]] = {
    TransactionState.DRAFT: frozenset({
        TransactionState.PLANNING,
        TransactionState.EXPIRED,
        TransactionState.SUPERSEDED,
    }),
    TransactionState.PLANNING: frozenset({
        TransactionState.VALIDATION_FAILED,
        TransactionState.AWAITING_APPROVAL,
        TransactionState.APPROVED,
        TransactionState.EXPIRED,
        TransactionState.SUPERSEDED,
    }),
    TransactionState.VALIDATION_FAILED: frozenset({TransactionState.SUPERSEDED}),
    TransactionState.AWAITING_APPROVAL: frozenset({
        TransactionState.APPROVED,
        TransactionState.EXPIRED,
        TransactionState.SUPERSEDED,
    }),
    TransactionState.APPROVED: frozenset({
        TransactionState.RESERVING,
        TransactionState.PREPARED,
        TransactionState.ABORTING,
        TransactionState.EXPIRED,
        TransactionState.SUPERSEDED,
    }),
    TransactionState.RESERVING: frozenset({
        TransactionState.PREPARED,
        TransactionState.ABORTING,
        TransactionState.MANUAL_RECOVERY_REQUIRED,
    }),
    TransactionState.PREPARED: frozenset({
        TransactionState.COMMITTING,
        TransactionState.ABORTING,
        TransactionState.EXPIRED,
    }),
    TransactionState.COMMITTING: frozenset({
        TransactionState.COMMITTED,
        TransactionState.COMMITTED_WITH_WARNINGS,
        TransactionState.RECONCILING,
        TransactionState.COMPENSATING,
        TransactionState.OUTCOME_UNCERTAIN,
        TransactionState.MANUAL_RECOVERY_REQUIRED,
    }),
    TransactionState.RECONCILING: frozenset({
        TransactionState.COMMITTED,
        TransactionState.COMMITTED_WITH_WARNINGS,
        TransactionState.COMPENSATING,
        TransactionState.OUTCOME_UNCERTAIN,
        TransactionState.MANUAL_RECOVERY_REQUIRED,
    }),
    TransactionState.COMPENSATING: frozenset({
        TransactionState.COMPENSATED,
        TransactionState.COMPENSATION_PARTIAL,
        TransactionState.MANUAL_RECOVERY_REQUIRED,
    }),
    TransactionState.ABORTING: frozenset({
        TransactionState.ABORTED,
        TransactionState.MANUAL_RECOVERY_REQUIRED,
    }),
    TransactionState.COMPENSATION_PARTIAL: frozenset({
        TransactionState.MANUAL_RECOVERY_REQUIRED,
    }),
    TransactionState.OUTCOME_UNCERTAIN: frozenset({
        TransactionState.RECONCILING,
        TransactionState.MANUAL_RECOVERY_REQUIRED,
    }),
}

_STEP_TRANSITIONS: dict[StepState, frozenset[StepState]] = {
    StepState.PROPOSED: frozenset({
        StepState.VALIDATED,
        StepState.BLOCKED,
        StepState.SKIPPED,
    }),
    StepState.VALIDATED: frozenset({
        StepState.AWAITING_APPROVAL,
        StepState.RESERVED,
        StepState.PREPARED,
        StepState.EXECUTING,
        StepState.BLOCKED,
        StepState.SKIPPED,
    }),
    StepState.AWAITING_APPROVAL: frozenset({
        StepState.RESERVED,
        StepState.PREPARED,
        StepState.EXECUTING,
        StepState.BLOCKED,
        StepState.SKIPPED,
    }),
    StepState.RESERVED: frozenset({
        StepState.PREPARED,
        StepState.EXECUTING,
        StepState.FAILED_BEFORE_EFFECT,
    }),
    StepState.PREPARED: frozenset({
        StepState.EXECUTING,
        StepState.FAILED_BEFORE_EFFECT,
    }),
    StepState.EXECUTING: frozenset({
        StepState.COMMITTED,
        StepState.FAILED_BEFORE_EFFECT,
        StepState.FAILED_AFTER_POSSIBLE_EFFECT,
        StepState.OUTCOME_UNKNOWN,
    }),
    StepState.COMMITTED: frozenset({StepState.COMPENSATING}),
    StepState.FAILED_AFTER_POSSIBLE_EFFECT: frozenset({
        StepState.OUTCOME_UNKNOWN,
        StepState.COMPENSATING,
        StepState.MANUALLY_RESOLVED,
    }),
    StepState.OUTCOME_UNKNOWN: frozenset({
        StepState.COMMITTED,
        StepState.FAILED_BEFORE_EFFECT,
        StepState.COMPENSATING,
        StepState.MANUALLY_RESOLVED,
    }),
    StepState.COMPENSATING: frozenset({
        StepState.COMPENSATED,
        StepState.COMPENSATION_FAILED,
    }),
    StepState.COMPENSATION_FAILED: frozenset({StepState.MANUALLY_RESOLVED}),
}


def transition_transaction(
    current: TransactionState | str,
    target: TransactionState | str,
) -> TransactionState:
    before = TransactionState(current)
    after = TransactionState(target)
    if after not in _TRANSACTION_TRANSITIONS.get(before, frozenset()):
        raise ValueError(f"invalid transaction transition: {before.value} -> {after.value}")
    return after


def transition_step(current: StepState | str, target: StepState | str) -> StepState:
    before = StepState(current)
    after = StepState(target)
    if after not in _STEP_TRANSITIONS.get(before, frozenset()):
        raise ValueError(f"invalid step transition: {before.value} -> {after.value}")
    return after


def utc_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")
