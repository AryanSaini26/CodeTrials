"""Transaction Intent v1 schema."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AuthoritySpec(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    authority_hash: str
    passport_hash: str
    capability_categories: list[str]
    resource_categories: list[str]
    expires_at: str
    limitations: list[str] = Field(default_factory=list)


class BudgetConstraints(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    max_steps: int = Field(default=20, ge=1, le=500)
    max_mutations: int = Field(default=10, ge=0, le=500)
    max_resources: int = Field(default=20, ge=1, le=1000)
    max_network_calls: int = Field(default=20, ge=0, le=1000)
    financial_authority_bucket: str = "none"
    time_limit_seconds: int = Field(default=3600, ge=1, le=86_400)


class ApprovalRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    category: str
    required_before_effect_classes: list[str] = Field(default_factory=list)
    approver_category: str = "human_operator"


class TransactionIntent(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1"] = "1"
    intent_id: str
    intent_version: int = Field(default=1, ge=1)
    sponsor_category: str
    sponsor_id_hash: str
    subject_agent_hash: str
    goal_category: str
    allowed_outcomes: list[str]
    prohibited_outcomes: list[str]
    resource_categories: list[str]
    authority: AuthoritySpec
    budget_constraints: BudgetConstraints
    deadline: str
    approval_requirements: list[ApprovalRequirement] = []
    privacy_profile: Literal["source_free"] = "source_free"
    limitations: list[str] = Field(default_factory=list)
    supersedes_intent_hash: str = ""
    evidence_origin: Literal["fixture", "sandbox", "emulated", "observed"] = "fixture"
