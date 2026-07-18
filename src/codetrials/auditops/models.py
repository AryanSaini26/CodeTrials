"""Public AuditOps v4.6 data contracts."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SCHEMA_VERSION = "4.6"

TestingResultStatus = Literal[
    "passed",
    "passed_with_observations",
    "failed",
    "inconclusive",
    "not_tested",
    "not_applicable",
    "environment_invalid",
    "evidence_missing",
    "reviewer_required",
]

ControlResultStatus = Literal[
    "supported",
    "partially_supported",
    "unsupported",
    "stale",
    "conflicting",
    "exception_approved",
    "remediation_in_progress",
    "requires_professional_judgment",
]

EngagementStatus = Literal[
    "draft",
    "scoped",
    "evidence_collection",
    "testing_ready",
    "testing_in_progress",
    "reviewer_review",
    "findings_issued",
    "remediation",
    "retesting",
    "technical_testing_complete",
    "annual_audit_support_ready",
    "expired",
    "suspended",
]

AuditOpsCommercialState = Literal[
    "fixture_research",
    "readiness_offer_ready",
    "partner_discovery",
    "qualified_partner",
    "paid_readiness_assessment",
    "partner_pilot_active",
    "technical_testing_completed",
    "recurring_workspace_proposed",
    "recurring_workspace_signed",
    "commercially_proven",
    "commercial_validation_failed",
]

AuditOpsProfile = Literal[
    "fixture",
    "vendor-readiness",
    "independent-review",
    "partner-workspace",
    "enterprise-review",
    "public-sample",
]


def utc_now() -> str:
    """Return an ISO-UTC timestamp."""

    return datetime.now(UTC).isoformat()


class SourceFreeAuditOpsModel(BaseModel):
    """Base class for source-free public AuditOps artifacts."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["4.6"] = SCHEMA_VERSION
    generated_at: str = Field(default_factory=utc_now)
    label: Literal["fixture", "sample", "sandbox", "observed"] = "fixture"
    privacy: str = "source-free AuditOps artifact; private audit material remains local"

