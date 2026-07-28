"""Shared v5.0 Twin vocabularies."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Literal

SCHEMA_VERSION = "5.0"

TwinProfile = Literal[
    "fixture",
    "explicit-state",
    "symbolic-bounded",
    "simulation",
    "hybrid",
    "ci",
    "enterprise-gateway",
    "public-sample",
    "production-disabled-by-default",
]


class VerificationStatus(StrEnum):
    INVARIANT_PROVED = "invariant_proved_for_declared_model"
    STATE_SPACE_EXHAUSTED = "state_space_exhausted_no_violation"
    NO_COUNTEREXAMPLE_WITHIN_BOUND = "no_counterexample_within_bound"
    COUNTEREXAMPLE_FOUND = "counterexample_found"
    CONDITIONALLY_VERIFIED = "conditionally_verified_with_guards"
    HUMAN_APPROVAL_REQUIRED = "human_approval_required"
    INCONCLUSIVE = "verification_inconclusive"
    BACKEND_FAILED = "backend_failed"
    MODEL_INVALID = "model_invalid"
    PROPERTY_INVALID = "property_invalid"
    MODEL_STALE = "model_stale"
    ENVIRONMENT_OUTSIDE_MODEL = "environment_outside_model"
    UNSUPPORTED = "unsupported"


class ReviewStatus(StrEnum):
    DRAFT = "draft"
    REVIEW_REQUIRED = "review_required"
    APPROVED = "approved"
    SUPERSEDED = "superseded"
    INVALIDATED = "invalidated"


def utc_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")
