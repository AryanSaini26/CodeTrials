"""Resource Precondition v1 capture and verification."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import make_id
from codetrials.transactions.resources.versions import ResourceVersion


class ResourcePrecondition(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1"] = "1"
    precondition_id: str
    resource_id: str
    resource_hash: str
    version_kind: str
    expected_value_hash: str
    captured_at: str
    evidence_origin: str


def capture_precondition(version: ResourceVersion) -> ResourcePrecondition:
    return ResourcePrecondition(
        precondition_id=make_id(
            "precondition",
            [version.resource_id, version.version_kind, version.value_hash],
        ),
        resource_id=version.resource_id,
        resource_hash=version.resource_hash,
        version_kind=version.version_kind,
        expected_value_hash=version.value_hash,
        captured_at=version.captured_at,
        evidence_origin=version.evidence_origin,
    )


def verify_precondition(
    precondition: ResourcePrecondition,
    observed: ResourceVersion,
) -> dict[str, object]:
    valid = (
        precondition.resource_id == observed.resource_id
        and precondition.resource_hash == observed.resource_hash
        and precondition.version_kind == observed.version_kind
        and precondition.expected_value_hash == observed.value_hash
    )
    return {
        "schema_version": "4.9",
        "precondition_id": precondition.precondition_id,
        "status": "passed" if valid else "failed",
        "reason_codes": [
            "TRANSACTION_PRECONDITION_PASSED"
            if valid
            else "TRANSACTION_PRECONDITION_FAILED"
        ],
    }
