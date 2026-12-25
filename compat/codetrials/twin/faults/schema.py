"""Fault Model v1."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class FaultCategory(StrEnum):
    CRASH = "crash"
    TIMEOUT_BEFORE_EFFECT = "timeout_before_effect"
    TIMEOUT_AFTER_POSSIBLE_EFFECT = "timeout_after_possible_effect"
    DUPLICATE_REQUEST = "duplicate_request"
    REORDERED_EVENT = "reordered_event"
    LOST_RESPONSE = "lost_response"
    STALE_READ = "stale_read"
    CONCURRENT_UPDATE = "concurrent_update"
    NETWORK_PARTITION = "network_partition"
    LEASE_EXPIRY = "lease_expiry"
    PARTICIPANT_RECOVERY = "participant_recovery"
    DELAYED_HUMAN_APPROVAL = "delayed_human_approval"
    INCORRECT_PARTICIPANT_DECLARATION = "incorrect_participant_declaration"


class Fault(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1"] = "1"
    fault_id: str
    category: FaultCategory
    inject_after_step: int = Field(ge=0)
    duration_steps: int = Field(default=1, ge=1)
    participant_category: str | None = None
    resource_category: str | None = None
    probability: float | None = Field(default=None, ge=0.0, le=1.0)
    limitations: tuple[str, ...] = ()
