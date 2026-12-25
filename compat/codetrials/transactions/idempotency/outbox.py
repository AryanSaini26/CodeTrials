"""Transactional outbox adapter with explicit delivery confirmation."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj, make_id


class OutboxEntry(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    outbox_id: str
    transaction_id: str
    step_id: str
    participant_id: str
    fingerprint: str
    message_hash: str
    state: Literal["pending", "sent", "confirmed", "failed"]
    created_at: str


class TransactionalOutbox:
    def __init__(self) -> None:
        self._entries: dict[str, OutboxEntry] = {}

    def stage(
        self,
        *,
        transaction_id: str,
        step_id: str,
        participant_id: str,
        fingerprint: str,
        message: object,
        created_at: str,
    ) -> OutboxEntry:
        outbox_id = make_id("outbox", [transaction_id, step_id, fingerprint])
        existing = self._entries.get(outbox_id)
        message_hash = hash_obj(message)
        if existing:
            if existing.message_hash != message_hash:
                raise ValueError("outbox payload mismatch")
            return existing
        entry = OutboxEntry(
            outbox_id=outbox_id,
            transaction_id=transaction_id,
            step_id=step_id,
            participant_id=participant_id,
            fingerprint=fingerprint,
            message_hash=message_hash,
            state="pending",
            created_at=created_at,
        )
        self._entries[outbox_id] = entry
        return entry

    def transition(
        self,
        outbox_id: str,
        target: Literal["sent", "confirmed", "failed"],
    ) -> OutboxEntry:
        current = self.get(outbox_id)
        allowed = {
            "pending": {"sent", "failed"},
            "sent": {"confirmed", "failed"},
        }
        if target not in allowed.get(current.state, set()):
            raise ValueError(f"invalid outbox transition: {current.state} -> {target}")
        updated = current.model_copy(update={"state": target})
        self._entries[outbox_id] = updated
        return updated

    def pending(self) -> tuple[OutboxEntry, ...]:
        return tuple(
            value
            for _, value in sorted(self._entries.items())
            if value.state in {"pending", "sent"}
        )

    def get(self, outbox_id: str) -> OutboxEntry:
        try:
            return self._entries[outbox_id]
        except KeyError as error:
            raise ValueError(f"unknown outbox entry: {outbox_id}") from error
