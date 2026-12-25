"""Transaction journal event schema and vocabulary."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

JournalEventType = Literal[
    "intent_recorded",
    "plan_compiled",
    "plan_approved",
    "preconditions_captured",
    "reservation_acquired",
    "step_prepared",
    "step_executed",
    "effect_confirmed",
    "effect_uncertain",
    "compensation_started",
    "compensation_confirmed",
    "manual_action_recorded",
    "transaction_finalized",
]


class JournalEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1"] = "1"
    transaction_id: str
    sequence: int = Field(ge=1)
    event_id: str
    event_type: JournalEventType
    occurred_at: str
    plan_hash: str
    step_id: str = ""
    participant_id: str = ""
    payload: dict[str, object] = Field(default_factory=dict)
    previous_hash: str
    event_hash: str
