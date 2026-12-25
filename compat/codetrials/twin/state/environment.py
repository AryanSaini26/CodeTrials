"""Bounded Operational Twin environment state."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.twin.state.variables import StateValue


class EnvironmentState(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    participant_availability: StateValue
    network_state: StateValue
    clock_bucket: StateValue
    queue_state: StateValue
    dependency_status: StateValue
    failure_status: StateValue
    human_approval_availability: StateValue
