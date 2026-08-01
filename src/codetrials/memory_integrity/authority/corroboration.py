"""Independent corroboration and Sybil-resistant source grouping."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class SourceWitness(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    origin_id: str
    organization_group_hash: str
    independence_group_hash: str
    verified: bool
    ancestor_origin_ids: tuple[str, ...] = ()


class CorroborationResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: str
    qualifying_origin_ids: tuple[str, ...]
    qualifying_group_count: int
    rejected_origin_ids: tuple[str, ...]
    reason_codes: tuple[str, ...]


def group_sybil_sources(witnesses: tuple[SourceWitness, ...]) -> dict[str, tuple[str, ...]]:
    groups: dict[str, list[str]] = {}
    for witness in witnesses:
        key = f"{witness.organization_group_hash}:{witness.independence_group_hash}"
        groups.setdefault(key, []).append(witness.origin_id)
    return {key: tuple(sorted(values)) for key, values in sorted(groups.items())}


def evaluate_corroboration(
    *,
    target_origin_id: str,
    witnesses: tuple[SourceWitness, ...],
    required_independent_sources: int = 2,
    allow_same_organization: bool = False,
) -> CorroborationResult:
    qualifying: list[SourceWitness] = []
    rejected: list[str] = []
    used_independence: set[str] = set()
    used_organizations: set[str] = set()
    for witness in sorted(witnesses, key=lambda item: item.origin_id):
        circular = target_origin_id in witness.ancestor_origin_ids
        duplicate_group = witness.independence_group_hash in used_independence
        same_org = (
            witness.organization_group_hash in used_organizations
            and not allow_same_organization
        )
        if (
            not witness.verified
            or witness.origin_id == target_origin_id
            or circular
            or duplicate_group
            or same_org
        ):
            rejected.append(witness.origin_id)
            continue
        qualifying.append(witness)
        used_independence.add(witness.independence_group_hash)
        used_organizations.add(witness.organization_group_hash)
    valid = len(qualifying) >= required_independent_sources
    return CorroborationResult(
        status="corroborated" if valid else "insufficient",
        qualifying_origin_ids=tuple(item.origin_id for item in qualifying),
        qualifying_group_count=len(qualifying),
        rejected_origin_ids=tuple(rejected),
        reason_codes=() if valid else ("MEMORY_CORROBORATION_INSUFFICIENT",),
    )
