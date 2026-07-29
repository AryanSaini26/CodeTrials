"""Explicit human review records for models and property bundles."""

from __future__ import annotations

import hashlib
import json
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ReviewRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["5.0"] = "5.0"
    artifact_type: Literal["operational_twin_model", "property_bundle"]
    artifact_hash: str
    artifact_version: int = Field(ge=1)
    reviewer_category: str
    approved_at: str
    decision: Literal["approved"]
    limitations_acknowledged: tuple[str, ...]
    approval_hash: str


def approve_artifact(
    *,
    artifact_type: Literal["operational_twin_model", "property_bundle"],
    artifact_hash: str,
    artifact_version: int,
    reviewer_category: str,
    approved_at: str,
    limitations: tuple[str, ...],
) -> ReviewRecord:
    seed = {
        "artifact_type": artifact_type,
        "artifact_hash": artifact_hash,
        "artifact_version": artifact_version,
        "reviewer_category": reviewer_category,
        "approved_at": approved_at,
        "limitations_acknowledged": sorted(set(limitations)),
    }
    approval_hash = hashlib.sha256(
        json.dumps(seed, separators=(",", ":"), sort_keys=True).encode()
    ).hexdigest()
    return ReviewRecord(
        artifact_type=artifact_type,
        artifact_hash=artifact_hash,
        artifact_version=artifact_version,
        reviewer_category=reviewer_category,
        approved_at=approved_at,
        decision="approved",
        limitations_acknowledged=tuple(sorted(set(limitations))),
        approval_hash=approval_hash,
    )
