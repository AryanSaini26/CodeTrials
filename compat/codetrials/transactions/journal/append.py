"""Journal event canonicalization and hash-chain construction."""

from __future__ import annotations

from codetrials.exchange.common import hash_obj, make_id
from codetrials.transactions.journal.schema import JournalEvent, JournalEventType


def event_hash(event: JournalEvent) -> str:
    return hash_obj(event.model_dump(mode="json", exclude={"event_hash"}))


def build_event(
    *,
    transaction_id: str,
    sequence: int,
    event_type: JournalEventType,
    occurred_at: str,
    plan_hash: str,
    previous_hash: str,
    payload: dict[str, object] | None = None,
    step_id: str = "",
    participant_id: str = "",
) -> JournalEvent:
    seed = [
        transaction_id,
        sequence,
        event_type,
        plan_hash,
        previous_hash,
        step_id,
        participant_id,
        payload or {},
    ]
    unsigned = JournalEvent(
        transaction_id=transaction_id,
        sequence=sequence,
        event_id=make_id("transaction-event", seed),
        event_type=event_type,
        occurred_at=occurred_at,
        plan_hash=plan_hash,
        step_id=step_id,
        participant_id=participant_id,
        payload=payload or {},
        previous_hash=previous_hash,
        event_hash="pending",
    )
    return unsigned.model_copy(update={"event_hash": event_hash(unsigned)})
