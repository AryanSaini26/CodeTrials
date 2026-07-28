"""Compensation Contract v1 and compiled plan models."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CompensationContract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1"] = "1"
    contract_id: str
    original_step_id: str
    participant_id: str
    compensation_operation: str
    required_evidence_hashes: list[str]
    run_after_compensation_steps: list[str] = Field(default_factory=list)
    idempotency_support: list[str] = Field(default_factory=list)
    precondition_hash: str
    expires_at: str
    human_approval_required: bool = False
    expected_residual_state: str
    limitations: list[str] = Field(default_factory=list)


class CompensationPlan(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "4.9"
    transaction_id: str
    plan_hash: str
    contracts: list[CompensationContract]
    execution_order: list[str]
    irreversible_step_ids: list[str]
    status: Literal["ready", "manual_recovery_required"]
