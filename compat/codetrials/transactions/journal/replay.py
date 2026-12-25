"""Deterministic journal replay using persisted plan decisions only."""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.transactions.journal.integrity import verify_journal
from codetrials.transactions.journal.schema import JournalEvent


@dataclass(frozen=True, slots=True)
class ReplayResult:
    status: str
    transaction_id: str
    through_sequence: int
    transaction_state: str
    step_states: dict[str, str]
    stored_plan_hash: str
    llm_calls: int = 0

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": "4.9",
            "status": self.status,
            "transaction_id": self.transaction_id,
            "through_sequence": self.through_sequence,
            "transaction_state": self.transaction_state,
            "step_states": dict(self.step_states),
            "stored_plan_hash": self.stored_plan_hash,
            "llm_calls": self.llm_calls,
        }


def replay_journal(events: list[JournalEvent]) -> ReplayResult:
    verification = verify_journal(events)
    if not verification.valid:
        raise ValueError("cannot replay a corrupt journal")
    transaction_state = "draft"
    step_states: dict[str, str] = {}
    plan_hash = ""
    for event in events:
        plan_hash = event.plan_hash or plan_hash
        state = event.payload.get("transaction_state")
        if isinstance(state, str):
            transaction_state = state
        step_state = event.payload.get("step_state")
        if event.step_id and isinstance(step_state, str):
            step_states[event.step_id] = step_state
        persisted = event.payload.get("persisted_decision")
        if persisted is not None and not isinstance(persisted, (str, int, float, bool, dict, list)):
            raise ValueError("persisted decision is not JSON-safe")
        cast("object", persisted)
    return ReplayResult(
        status="complete",
        transaction_id=events[0].transaction_id if events else "",
        through_sequence=len(events),
        transaction_state=transaction_state,
        step_states=step_states,
        stored_plan_hash=plan_hash,
    )
