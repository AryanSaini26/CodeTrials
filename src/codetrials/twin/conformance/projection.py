"""Project existing transaction evidence into source-free Twin transitions."""

from __future__ import annotations

from typing import cast

from pydantic import BaseModel, ConfigDict, Field

from codetrials.exchange.common import hash_obj
from codetrials.transactions.journal import JournalEvent
from codetrials.transactions.receipts import SignedTransactionReceipt


class RuntimeTraceEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    sequence: int = Field(ge=1)
    transition_id: str
    participant_category: str
    source_state_hash: str = ""
    target_state_hash: str = ""
    outcome_category: str
    duration_bucket: str = "unknown"
    property_violation_ids: tuple[str, ...] = ()
    observation_status: str = "observed"
    source_category: str
    evidence_hash: str


class RuntimeTraceProjection(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "1"
    transaction_hash: str
    plan_hash: str
    events: tuple[RuntimeTraceEvent, ...]
    source_categories: tuple[str, ...]
    limitations: tuple[str, ...] = (
        "projection contains source-free categories and hashes only",
        "absence of an observation does not prove absence of an effect",
    )


def _property_ids(payload: dict[str, object]) -> tuple[str, ...]:
    value = payload.get("property_violation_ids")
    if not isinstance(value, list):
        return ()
    return tuple(sorted(str(item) for item in cast("list[object]", value)))


def project_journal(events: list[JournalEvent]) -> RuntimeTraceProjection:
    ordered = sorted(events, key=lambda event: event.sequence)
    projected = tuple(
        RuntimeTraceEvent(
            sequence=index,
            transition_id=event.step_id or event.event_type,
            participant_category=event.participant_id or "transaction_coordinator",
            source_state_hash=str(event.payload.get("source_state_hash", "")),
            target_state_hash=str(event.payload.get("target_state_hash", "")),
            outcome_category=str(
                event.payload.get("step_state", event.event_type)
            ),
            duration_bucket=str(event.payload.get("duration_bucket", "unknown")),
            property_violation_ids=_property_ids(event.payload),
            observation_status=str(
                event.payload.get("observation_status", "observed")
            ),
            source_category="transaction_journal",
            evidence_hash=event.event_hash,
        )
        for index, event in enumerate(ordered, start=1)
    )
    plan_hash = ordered[-1].plan_hash if ordered else ""
    transaction = ordered[0].transaction_id if ordered else ""
    return RuntimeTraceProjection(
        transaction_hash=hash_obj({"transaction_id": transaction}),
        plan_hash=plan_hash,
        events=projected,
        source_categories=("transaction_journal",),
    )


def project_receipts(
    receipts: list[SignedTransactionReceipt],
) -> RuntimeTraceProjection:
    projected = tuple(
        RuntimeTraceEvent(
            sequence=index,
            transition_id=receipt.step_id or receipt.receipt_type,
            participant_category=receipt.participant_id or "transaction_coordinator",
            source_state_hash=receipt.binding_hashes.get("source_state", ""),
            target_state_hash=receipt.binding_hashes.get("target_state", ""),
            outcome_category=receipt.outcome_category,
            property_violation_ids=tuple(
                sorted(
                    code.removeprefix("property:")
                    for code in receipt.reason_codes
                    if code.startswith("property:")
                )
            ),
            source_category="transaction_receipt",
            evidence_hash=receipt.receipt_hash(),
        )
        for index, receipt in enumerate(receipts, start=1)
    )
    return RuntimeTraceProjection(
        transaction_hash=hash_obj({
            "transaction_id": receipts[0].transaction_id if receipts else ""
        }),
        plan_hash=receipts[0].plan_hash if receipts else "",
        events=projected,
        source_categories=("transaction_receipt",),
    )
