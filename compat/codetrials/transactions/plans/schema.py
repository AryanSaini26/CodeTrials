"""Transaction Plan v1 schema."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class RetryRule(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    max_attempts: int = Field(default=1, ge=1, le=10)
    retryable_failure_categories: list[str] = Field(default_factory=list)
    retry_after_unknown_outcome: Literal[False] = False


class PlanBranch(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    branch_id: str
    condition_category: str
    allowed_step_ids: list[str]
    max_selections: int = Field(default=1, ge=1, le=10)


class PlanStep(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    step_id: str
    participant_id: str
    operation_category: str
    effect_class: str
    resource_category: str
    resource_hash: str
    arguments_hash: str
    dependencies: list[str] = Field(default_factory=list)
    precondition_ids: list[str] = Field(default_factory=list)
    reservation_required: bool = False
    permit_required: bool = True
    retry: RetryRule = Field(default_factory=RetryRule)
    compensation_operation: str = ""
    invariant_ids: list[str] = Field(default_factory=list)
    approval_required: bool = False
    expected_state_category: str
    requested_guarantee: str = "best_effort"


class TransactionPlan(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1"] = "1"
    plan_id: str
    plan_version: int = Field(default=1, ge=1)
    intent_hash: str
    authority_hash: str
    passport_hash: str
    steps: list[PlanStep]
    participant_ids: list[str]
    precondition_ids: list[str] = Field(default_factory=list)
    reservation_ids: list[str] = Field(default_factory=list)
    invariant_ids: list[str] = Field(default_factory=list)
    branches: list[PlanBranch] = []
    approval_boundaries: list[str] = Field(default_factory=list)
    final_step_ids: list[str]
    expected_final_state: str
    status: Literal["draft", "frozen", "superseded"] = "draft"
    supersedes_plan_hash: str = ""
    limitations: list[str] = Field(default_factory=list)
