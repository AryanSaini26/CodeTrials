"""Journal sequence and hash-chain integrity verification."""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.transactions.journal.append import event_hash
from codetrials.transactions.journal.schema import JournalEvent
from codetrials.transactions.journal.storage import GENESIS_HASH


@dataclass(frozen=True, slots=True)
class JournalVerification:
    valid: bool
    event_count: int
    head_hash: str
    errors: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": "4.9",
            "valid": self.valid,
            "event_count": self.event_count,
            "head_hash": self.head_hash,
            "errors": list(self.errors),
        }


def verify_journal(events: list[JournalEvent]) -> JournalVerification:
    errors: list[str] = []
    previous = GENESIS_HASH
    seen: set[str] = set()
    transaction_id = events[0].transaction_id if events else ""
    for index, event in enumerate(events, start=1):
        if event.sequence != index:
            errors.append(f"sequence mismatch at {index}")
        if event.event_id in seen:
            errors.append(f"duplicate event id at {index}")
        seen.add(event.event_id)
        if event.transaction_id != transaction_id:
            errors.append(f"transaction mismatch at {index}")
        if event.previous_hash != previous:
            errors.append(f"previous hash mismatch at {index}")
        if event.event_hash != event_hash(event):
            errors.append(f"event hash mismatch at {index}")
        previous = event.event_hash
    return JournalVerification(
        valid=not errors,
        event_count=len(events),
        head_hash=previous,
        errors=tuple(errors),
    )
