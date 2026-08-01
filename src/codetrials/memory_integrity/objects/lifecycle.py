"""Deterministic Memory Object lifecycle validation."""

from __future__ import annotations

from codetrials.memory_integrity.objects.types import (
    AuthorityClass,
    InfluenceLevel,
    LifecycleStatus,
)

NON_INFLUENCING_STATUSES = frozenset(
    {
        LifecycleStatus.QUARANTINED,
        LifecycleStatus.DISPUTED,
        LifecycleStatus.SUPERSEDED,
        LifecycleStatus.STALE,
        LifecycleStatus.RESTRICTED,
        LifecycleStatus.REVOKED,
        LifecycleStatus.REPAIR_PENDING,
        LifecycleStatus.TOMBSTONED,
        LifecycleStatus.DELETION_PENDING,
        LifecycleStatus.DELETED,
        LifecycleStatus.DELETION_UNVERIFIED,
    }
)


def lifecycle_errors(
    status: LifecycleStatus,
    authority: AuthorityClass,
    influence: InfluenceLevel,
) -> tuple[str, ...]:
    errors: list[str] = []
    if status in NON_INFLUENCING_STATUSES and influence is not InfluenceLevel.PROHIBITED:
        errors.append("non_influencing_status_requires_prohibited_influence")
    if authority in {AuthorityClass.DISPUTED, AuthorityClass.PROHIBITED} and (
        influence is not InfluenceLevel.PROHIBITED
    ):
        errors.append("restricted_authority_requires_prohibited_influence")
    if status is LifecycleStatus.ACTIVE and authority is AuthorityClass.UNTRUSTED_OBSERVATION:
        errors.append("untrusted_observation_cannot_be_active")
    return tuple(errors)
