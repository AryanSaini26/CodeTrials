"""Property Specification v1 and explicit assumption schema."""

from __future__ import annotations

import hashlib
import json
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from codetrials.twin.ir.expressions import Expression
from codetrials.twin.models import ReviewStatus


class PropertyCategory(StrEnum):
    SAFETY = "safety"
    BOUNDED_LIVENESS = "bounded_liveness"
    ORDERING = "ordering"
    AUTHORIZATION = "authorization"
    SEGREGATION_OF_DUTIES = "segregation_of_duties"
    RESOURCE_CONSISTENCY = "resource_consistency"
    TRANSACTION_ATOMICITY = "transaction_atomicity"
    COMPENSATION = "compensation"
    IDEMPOTENCY = "idempotency"
    DATA_FLOW = "data_flow"
    CONFIDENTIALITY = "confidentiality"
    INTEGRITY = "integrity"
    AVAILABILITY = "availability"
    BUDGET = "budget"
    HUMAN_APPROVAL = "human_approval"
    TEMPORAL_DEADLINE = "temporal_deadline"
    CONVERGENCE = "convergence"
    DEADLOCK_FREEDOM = "deadlock_freedom"
    STARVATION_FREEDOM = "starvation_freedom"
    CUSTOM_REVIEWED = "custom_reviewed"


class Assumption(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    assumption_id: str = Field(pattern=r"^assumption-[a-z0-9_-]{3,64}$")
    category: Literal[
        "fair_scheduling",
        "network_outage_bound",
        "retry_bound",
        "honest_receipt",
        "queue_bound",
        "finite_agent_set",
        "bounded_resources",
        "fault_bound",
        "environment",
    ]
    bound: int | None = Field(default=None, ge=0)
    value_category: str
    review_status: ReviewStatus = ReviewStatus.REVIEW_REQUIRED
    limitations: tuple[str, ...] = ()


class PropertySpecification(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1"] = "1"
    property_id: str = Field(pattern=r"^property-[a-z0-9_-]{3,80}$")
    property_version: int = Field(default=1, ge=1)
    category: PropertyCategory
    applies_to: Literal["state", "transition", "path", "information_flow"]
    predicate: Expression
    bound: int | None = Field(default=None, ge=1)
    assumption_ids: tuple[str, ...] = ()
    severity: Literal["low", "medium", "high", "critical"] = "high"
    review_status: ReviewStatus = ReviewStatus.REVIEW_REQUIRED
    generated: bool = True
    limitations: tuple[str, ...] = ()

    @model_validator(mode="after")
    def category_requirements(self) -> PropertySpecification:
        if self.category in {
            PropertyCategory.BOUNDED_LIVENESS,
            PropertyCategory.TEMPORAL_DEADLINE,
            PropertyCategory.STARVATION_FREEDOM,
        } and self.bound is None:
            raise ValueError("bounded temporal properties require an explicit bound")
        if self.review_status is ReviewStatus.APPROVED and self.generated:
            raise ValueError("generated property must be copied into a reviewed approved version")
        return self

    def digest(self) -> str:
        return hashlib.sha256(
            json.dumps(
                self.model_dump(mode="json"), separators=(",", ":"), sort_keys=True
            ).encode()
        ).hexdigest()


class PropertyBundle(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["5.0"] = "5.0"
    profile: str
    bundle_version: int = Field(default=1, ge=1)
    properties: tuple[PropertySpecification, ...] = Field(min_length=1)
    assumptions: tuple[Assumption, ...] = ()
    review_status: ReviewStatus = ReviewStatus.REVIEW_REQUIRED

    def digest(self) -> str:
        return hashlib.sha256(
            json.dumps(
                self.model_dump(mode="json"), separators=(",", ":"), sort_keys=True
            ).encode()
        ).hexdigest()
