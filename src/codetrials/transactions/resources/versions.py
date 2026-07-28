"""Source-free captured resource versions."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj
from codetrials.transactions.models import utc_now
from codetrials.transactions.resources.identifiers import ResourceIdentifier

VersionKind = Literal[
    "version_equality",
    "etag",
    "commit_sha",
    "row_version",
    "object_generation",
    "state_category",
    "existence",
    "nonexistence",
    "capacity",
    "policy_state",
]


class ResourceVersion(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    resource_id: str
    resource_hash: str
    version_kind: VersionKind
    value_hash: str
    captured_at: str
    evidence_origin: Literal["fixture", "sandbox", "emulated", "observed"] = "fixture"


def capture_version(
    resource: ResourceIdentifier,
    kind: VersionKind,
    value: object,
    *,
    captured_at: str | None = None,
    evidence_origin: Literal["fixture", "sandbox", "emulated", "observed"] = "fixture",
) -> ResourceVersion:
    return ResourceVersion(
        resource_id=resource.resource_id,
        resource_hash=resource.resource_hash,
        version_kind=kind,
        value_hash=hash_obj(value),
        captured_at=captured_at or utc_now(),
        evidence_origin=evidence_origin,
    )
