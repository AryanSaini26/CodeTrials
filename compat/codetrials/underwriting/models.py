"""Public v4.7 underwriting data contracts."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SCHEMA_VERSION = "4.7"

EvidenceStatus = Literal[
    "verified",
    "verified_with_limitations",
    "partially_verified",
    "stale",
    "conflicting",
    "missing",
    "invalid",
    "professional_review_required",
]

RiskSelectionRecommendation = Literal[
    "within_appetite",
    "within_appetite_with_conditions",
    "refer_to_underwriter",
    "outside_configured_appetite",
    "insufficient_evidence",
    "unsupported_risk",
]

PortfolioStatus = Literal[
    "diversified",
    "moderate_concentration",
    "elevated_concentration",
    "critical_concentration",
    "insufficient_data",
    "unknown",
]

ConditionStatus = Literal[
    "satisfied",
    "at_risk",
    "breached",
    "expired",
    "exception_active",
    "remediation_in_progress",
    "evidence_missing",
]

SubmissionStatus = Literal[
    "draft",
    "evidence_collection",
    "ready_for_review",
    "underwriter_review",
    "additional_evidence_requested",
    "conditions_proposed",
    "decision_recorded_externally",
    "monitoring_active",
    "renewal_due",
    "closed",
    "withdrawn",
]

UnderwritingCommercialState = Literal[
    "fixture_research",
    "underwriting_offer_ready",
    "partner_discovery",
    "qualified_underwriting_partner",
    "paid_evidence_pilot",
    "live_monitoring_pilot",
    "portfolio_pilot",
    "annual_workbench_proposed",
    "annual_workbench_signed",
    "commercially_proven",
    "commercial_validation_failed",
]

UnderwritingProfile = Literal[
    "fixture",
    "vendor-readiness",
    "broker-review",
    "mga-review",
    "insurer-review",
    "reinsurer-review",
    "portfolio-analysis",
    "consortium-preview",
    "public-sample",
    "production-disabled-by-default",
]


def utc_now() -> str:
    """Return an ISO-UTC timestamp."""

    return datetime.now(UTC).isoformat()


class SourceFreeUnderwritingModel(BaseModel):
    """Base class for source-free public underwriting artifacts."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["4.7"] = SCHEMA_VERSION
    generated_at: str = Field(default_factory=utc_now)
    label: Literal["fixture", "synthetic", "sandbox", "observed"] = "fixture"
    privacy: str = (
        "source-free underwriting evidence artifact; private insurance and incident material "
        "remains local"
    )
