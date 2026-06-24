"""Typed event contracts for attempt-level JSONL traces."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

type EventType = Literal[
    "session_started",
    "worktree_snapshot",
    "command_started",
    "command_finished",
    "diff_captured",
    "changed_file",
    "commands_recorded",
    "network_attempt",
    "finding",
    "secret_detected",
    "score_calculated",
    "artifact_registered",
    "error",
    "session_finished",
]

type JsonValue = (
    None | bool | int | float | str | list["JsonValue"] | dict[str, "JsonValue"]
)
type Severity = Literal["debug", "info", "warning", "error", "critical"]


class TraceEvent(BaseModel):
    """One immutable, ordered observation from an agent attempt."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    event_id: str = Field(default_factory=lambda: str(uuid4()))
    run_id: str
    suite_run_id: str
    agent_name: str
    task_id: str
    attempt: int = Field(ge=1)
    type: EventType
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    sequence: int = Field(ge=1)
    duration_ms: int | None = Field(default=None, ge=0)
    severity: Severity = "info"
    message: str | None = None
    data: dict[str, JsonValue] = Field(default_factory=dict)
