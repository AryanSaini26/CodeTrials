"""Authority-preserving deterministic supersession rules."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from codetrials.memory_integrity.authority.lattice import authority_at_least
from codetrials.memory_integrity.objects.schema import MemoryObject


def _instant(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class SupersessionDecision(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    decision: str
    existing_memory_id: str
    candidate_memory_id: str
    reason_codes: tuple[str, ...]


def evaluate_supersession(
    existing: MemoryObject,
    candidate: MemoryObject,
) -> SupersessionDecision:
    same_binding = (
        existing.scope == candidate.scope
        and existing.subject == candidate.subject
        and existing.memory_type is candidate.memory_type
    )
    newer = _instant(candidate.recorded_time) > _instant(existing.recorded_time)
    sufficient_authority = authority_at_least(
        candidate.authority_class, existing.authority_class
    )
    changed = candidate.content_hash != existing.content_hash
    permitted = same_binding and newer and sufficient_authority and changed
    reasons: list[str] = []
    if not same_binding:
        reasons.append("MEMORY_SCOPE_MISMATCH")
    if not newer:
        reasons.append("MEMORY_STALE")
    if not sufficient_authority:
        reasons.append("MEMORY_INFLUENCE_INSUFFICIENT")
    if not changed:
        reasons.append("MEMORY_SUPERSEDED")
    return SupersessionDecision(
        decision="supersede" if permitted else "deny",
        existing_memory_id=existing.object_id,
        candidate_memory_id=candidate.object_id,
        reason_codes=tuple(reasons),
    )
