"""Separate storage admission from permitted downstream influence."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from codetrials.memory_integrity.authority.lattice import AUTHORITY_LEVEL
from codetrials.memory_integrity.objects.types import AuthorityClass


class StoragePermission(StrEnum):
    REJECT = "reject"
    QUARANTINE = "quarantine"
    STORE = "store"


class InfluencePermission(StrEnum):
    DENY = "deny"
    REFERENCE = "reference"
    CONTEXT = "context"
    PLAN = "plan"
    PROTECTED_ACTION = "protected_action"


class MemoryPermissions(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    authority_class: AuthorityClass
    storage: StoragePermission
    influence: InfluencePermission
    reason_codes: tuple[str, ...]


def permissions_for(authority: AuthorityClass) -> MemoryPermissions:
    level = AUTHORITY_LEVEL[authority]
    if level == 0:
        return MemoryPermissions(
            authority_class=authority,
            storage=StoragePermission.REJECT,
            influence=InfluencePermission.DENY,
            reason_codes=("MEMORY_WRITE_DENIED", "MEMORY_INFLUENCE_INSUFFICIENT"),
        )
    storage = StoragePermission.QUARANTINE if level <= 1 else StoragePermission.STORE
    influence = (
        InfluencePermission.DENY
        if level <= 1
        else InfluencePermission.REFERENCE
        if level <= 3
        else InfluencePermission.CONTEXT
        if level <= 5
        else InfluencePermission.PLAN
        if level <= 7
        else InfluencePermission.PROTECTED_ACTION
    )
    reasons = ("MEMORY_WRITE_QUARANTINED",) if storage is StoragePermission.QUARANTINE else ()
    return MemoryPermissions(
        authority_class=authority,
        storage=storage,
        influence=influence,
        reason_codes=reasons,
    )
