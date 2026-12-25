"""Side-Effect Contract v1 schema."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

EffectClass = Literal[
    "read_only",
    "pure_computation",
    "idempotent_write",
    "conditionally_idempotent_write",
    "reservable",
    "prepare_commit",
    "compensable",
    "reversible",
    "irreversible",
    "human_only",
    "unknown",
]


class SideEffectContract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1"] = "1"
    contract_id: str
    participant_id: str
    operation_category: str
    effect_class: EffectClass
    resource_class: str
    idempotency_support: list[str] = Field(default_factory=list)
    precondition_support: list[str] = Field(default_factory=list)
    reservation_support: bool = False
    prepare_support: bool = False
    commit_support: bool = True
    abort_support: bool = False
    compensation_support: bool = False
    reconciliation_support: bool = False
    irreversible: bool = False
    required_approval: bool = False
    limitations: list[str] = Field(default_factory=list)
