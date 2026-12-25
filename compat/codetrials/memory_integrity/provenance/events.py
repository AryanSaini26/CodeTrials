"""Append-only, hash-chained Memory Event Ledger."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from codetrials.exchange.common import hash_obj

GENESIS_HASH = "sha256:" + "0" * 64


class MemoryEventType(StrEnum):
    WRITE_PROPOSED = "write_proposed"
    WRITE_ADMITTED = "write_admitted"
    WRITE_QUARANTINED = "write_quarantined"
    MEMORY_DERIVED = "memory_derived"
    MEMORY_CONSOLIDATED = "memory_consolidated"
    MEMORY_RETRIEVED = "memory_retrieved"
    CONTEXT_ASSEMBLED = "context_assembled"
    INFLUENCE_RECORDED = "influence_recorded"
    STATUS_CHANGED = "status_changed"
    MEMORY_REPAIRED = "memory_repaired"
    MEMORY_TOMBSTONED = "memory_tombstoned"
    MEMORY_DELETED = "memory_deleted"


class MemoryEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-event.v1"
    event_id: str
    sequence: int = Field(ge=1)
    event_type: MemoryEventType
    occurred_at: str
    memory_id: str
    actor_origin_id: str
    related_hashes: tuple[str, ...] = ()
    reason_codes: tuple[str, ...] = ()
    lamport_clock: int | None = Field(default=None, ge=0)
    version_vector: tuple[tuple[str, int], ...] = ()
    previous_hash: str
    event_hash: str

    def hash_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"event_hash"})


class MemoryEventLedger(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-event-ledger.v1"
    artifact_type: str = "memory_event_ledger"
    events: tuple[MemoryEvent, ...] = ()
    head_hash: str = GENESIS_HASH


def append_event(
    ledger: MemoryEventLedger,
    *,
    event_type: MemoryEventType,
    occurred_at: str,
    memory_id: str,
    actor_origin_id: str,
    related_hashes: tuple[str, ...] = (),
    reason_codes: tuple[str, ...] = (),
    lamport_clock: int | None = None,
    version_vector: tuple[tuple[str, int], ...] = (),
) -> MemoryEventLedger:
    sequence = len(ledger.events) + 1
    event_id = "event-" + hash_obj(
        {
            "sequence": sequence,
            "event_type": event_type.value,
            "occurred_at": occurred_at,
            "memory_id": memory_id,
            "previous_hash": ledger.head_hash,
        }
    ).removeprefix("sha256:")[:24]
    pending = MemoryEvent(
        event_id=event_id,
        sequence=sequence,
        event_type=event_type,
        occurred_at=occurred_at,
        memory_id=memory_id,
        actor_origin_id=actor_origin_id,
        related_hashes=related_hashes,
        reason_codes=reason_codes,
        lamport_clock=lamport_clock,
        version_vector=version_vector,
        previous_hash=ledger.head_hash,
        event_hash="pending",
    )
    event = pending.model_copy(update={"event_hash": hash_obj(pending.hash_payload())})
    return ledger.model_copy(
        update={"events": (*ledger.events, event), "head_hash": event.event_hash}
    )


def verify_event_ledger(ledger: MemoryEventLedger) -> bool:
    previous = GENESIS_HASH
    for sequence, event in enumerate(ledger.events, start=1):
        if event.sequence != sequence or event.previous_hash != previous:
            return False
        if event.event_hash != hash_obj(event.hash_payload()):
            return False
        previous = event.event_hash
    return ledger.head_hash == previous
