"""Fixture messaging primitives: producer dedup, inbox, outbox, confirmation."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MessageRecord:
    message_id: str
    payload_hash: str
    delivery_confirmed: bool = False


class FixtureMessageParticipant:
    def __init__(self) -> None:
        self.outbox: dict[str, MessageRecord] = {}
        self.inbox: set[str] = set()

    def produce(self, message_id: str, payload_hash: str) -> MessageRecord:
        existing = self.outbox.get(message_id)
        if existing:
            if existing.payload_hash != payload_hash:
                raise ValueError("same message id used with a different payload")
            return existing
        record = MessageRecord(message_id, payload_hash)
        self.outbox[message_id] = record
        return record

    def consume_once(self, message_id: str) -> bool:
        if message_id in self.inbox:
            return False
        self.inbox.add(message_id)
        return True

    def confirm(self, message_id: str) -> MessageRecord:
        record = self.outbox[message_id]
        confirmed = MessageRecord(record.message_id, record.payload_hash, True)
        self.outbox[message_id] = confirmed
        return confirmed

