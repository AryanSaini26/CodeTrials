"""Durable source-free transaction snapshots bound to a journal head."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj
from codetrials.transactions.journal.integrity import verify_journal
from codetrials.transactions.journal.schema import JournalEvent


class TransactionSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "4.9"
    transaction_id: str
    through_sequence: int
    journal_head_hash: str
    transaction_state: str
    step_states: dict[str, str]
    created_at: str
    snapshot_hash: str


def build_snapshot(
    events: list[JournalEvent],
    *,
    transaction_state: str,
    step_states: dict[str, str],
    created_at: str,
) -> TransactionSnapshot:
    verification = verify_journal(events)
    if not verification.valid or not events:
        raise ValueError("cannot snapshot an invalid or empty journal")
    values: dict[str, object] = {
        "transaction_id": events[0].transaction_id,
        "through_sequence": len(events),
        "journal_head_hash": verification.head_hash,
        "transaction_state": transaction_state,
        "step_states": dict(sorted(step_states.items())),
        "created_at": created_at,
    }
    return TransactionSnapshot(
        transaction_id=events[0].transaction_id,
        through_sequence=len(events),
        journal_head_hash=verification.head_hash,
        transaction_state=transaction_state,
        step_states=dict(sorted(step_states.items())),
        created_at=created_at,
        snapshot_hash=hash_obj(values),
    )


def verify_snapshot(snapshot: TransactionSnapshot, events: list[JournalEvent]) -> bool:
    values = snapshot.model_dump(mode="json", exclude={"schema_version", "snapshot_hash"})
    verification = verify_journal(events[: snapshot.through_sequence])
    return (
        snapshot.snapshot_hash == hash_obj(values)
        and verification.valid
        and verification.head_hash == snapshot.journal_head_hash
    )
