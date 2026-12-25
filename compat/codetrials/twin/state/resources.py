"""Source-free operational resource state."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from codetrials.twin.state.variables import StateValue


class ResourceState(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    resource_id: str = Field(pattern=r"^resource-[a-f0-9]{16,64}$")
    resource_category: str
    version: StateValue
    ownership: StateValue
    capacity: StateValue
    status: StateValue
    permission_state: StateValue
    lock_or_lease_state: StateValue
    deployment_state: StateValue
    transaction_state: StateValue
    approval_state: StateValue
