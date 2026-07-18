"""Typed public data contracts for TrustOps v4.5."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SCHEMA_VERSION = "4.5"

AnswerSupportStatus = Literal[
    "verified",
    "verified_with_limitations",
    "partially_supported",
    "stale",
    "conflicting",
    "unsupported",
    "requires_human_answer",
    "not_applicable",
]

CommercialEvidenceMode = Literal[
    "fixture_research",
    "observed_problem_validated",
    "design_partner_ready",
    "paid_pilot_active",
    "commercially_proven",
]

TrustOpsProfile = Literal[
    "fixture",
    "local-private",
    "buyer-review",
    "partner-review",
    "public-sample",
]


def utc_now() -> str:
    """Return an ISO-UTC timestamp with explicit UTC offset."""

    return datetime.now(UTC).isoformat()


class SourceFreeModel(BaseModel):
    """Base model for source-free public TrustOps artifacts."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["4.5"] = SCHEMA_VERSION
    generated_at: str = Field(default_factory=utc_now)
    label: Literal["local_demo", "fixture", "sample", "observed"] = "fixture"
    privacy: str = "source-free TrustOps artifact; private review inputs remain local"

