"""Non-destructive journal compaction proof."""

from __future__ import annotations

from codetrials.exchange.common import hash_obj
from codetrials.transactions.journal.integrity import verify_journal
from codetrials.transactions.journal.schema import JournalEvent


def build_compaction_record(
    events: list[JournalEvent], *, retain_tail: int = 20
) -> dict[str, object]:
    verification = verify_journal(events)
    if not verification.valid:
        raise ValueError("cannot compact a corrupt journal")
    archived = events[:-retain_tail] if retain_tail > 0 else events
    return {
        "schema_version": "4.9",
        "artifact_type": "journal_compaction_record",
        "transaction_id": events[0].transaction_id if events else "",
        "original_event_count": len(events),
        "archived_event_count": len(archived),
        "retained_event_count": len(events) - len(archived),
        "original_head_hash": verification.head_hash,
        "archive_hash": hash_obj([
            event.model_dump(mode="json") for event in archived
        ]),
        "destructive_compaction": False,
        "verification_history_preserved": True,
    }
