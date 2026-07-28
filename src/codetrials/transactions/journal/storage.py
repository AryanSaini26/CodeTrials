"""Append-and-fsync JSONL journal storage with an exclusive writer lock."""

from __future__ import annotations

import fcntl
import json
import os
from pathlib import Path
from typing import cast

from codetrials.transactions.journal.append import build_event
from codetrials.transactions.journal.schema import JournalEvent, JournalEventType
from codetrials.transactions.privacy import assert_public_artifact

GENESIS_HASH = "sha256:transaction-journal-genesis"


class DurableTransactionJournal:
    def __init__(self, path: Path, transaction_id: str) -> None:
        self.path = path
        self.transaction_id = transaction_id
        if path.exists() and path.is_symlink():
            raise ValueError("journal path must not be a symlink")
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.parent.is_symlink():
            raise ValueError("journal parent must not be a symlink")
        self.lock_path = path.with_suffix(path.suffix + ".lock")

    def append(
        self,
        event_type: JournalEventType,
        *,
        occurred_at: str,
        plan_hash: str,
        payload: dict[str, object] | None = None,
        step_id: str = "",
        participant_id: str = "",
    ) -> JournalEvent:
        assert_public_artifact(payload or {}, source="transaction-journal-event")
        with self.lock_path.open("a+", encoding="utf-8") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            events = self.read()
            sequence = len(events) + 1
            previous_hash = events[-1].event_hash if events else GENESIS_HASH
            event = build_event(
                transaction_id=self.transaction_id,
                sequence=sequence,
                event_type=event_type,
                occurred_at=occurred_at,
                plan_hash=plan_hash,
                previous_hash=previous_hash,
                payload=payload,
                step_id=step_id,
                participant_id=participant_id,
            )
            line = json.dumps(
                event.model_dump(mode="json"), sort_keys=True, separators=(",", ":")
            )
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")
                handle.flush()
                os.fsync(handle.fileno())
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
            return event

    def read(self) -> list[JournalEvent]:
        if not self.path.exists():
            return []
        if self.path.is_symlink():
            raise ValueError("journal path must not be a symlink")
        events: list[JournalEvent] = []
        for line_number, line in enumerate(
            self.path.read_text(encoding="utf-8").splitlines(), start=1
        ):
            if not line.strip():
                continue
            try:
                payload: object = json.loads(line)
                if not isinstance(payload, dict):
                    raise ValueError("event must be an object")
                event = JournalEvent.model_validate(cast("dict[str, object]", payload))
            except (json.JSONDecodeError, ValueError) as error:
                raise ValueError(f"corrupt journal line {line_number}") from error
            if event.transaction_id != self.transaction_id:
                raise ValueError(f"journal transaction mismatch at line {line_number}")
            events.append(event)
        return events
