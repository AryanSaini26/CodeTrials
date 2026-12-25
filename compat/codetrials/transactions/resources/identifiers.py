"""Anonymous resource identifiers."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj, make_id


class ResourceIdentifier(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    resource_id: str
    resource_category: str
    resource_hash: str


def identify_resource(resource_category: str, source_free_reference: object) -> ResourceIdentifier:
    digest = hash_obj(source_free_reference)
    return ResourceIdentifier(
        resource_id=make_id("transaction-resource", [resource_category, digest]),
        resource_category=resource_category,
        resource_hash=digest,
    )
