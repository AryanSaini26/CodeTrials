"""Explicit contradiction sets that similarity cannot resolve."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj
from codetrials.memory_integrity.objects.schema import MemoryObject


class ContradictionSet(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-contradiction-set.v1"
    contradiction_id: str
    member_memory_ids: tuple[str, ...]
    content_hashes: tuple[str, ...]
    status: str
    automatic_resolution_allowed: bool = False
    resolution_basis: str = "explicit_authority_or_review_required"
    reason_codes: tuple[str, ...] = ("MEMORY_CONTRADICTION_UNRESOLVED",)


def build_contradiction_set(memories: tuple[MemoryObject, ...]) -> ContradictionSet:
    if len(memories) < 2:
        raise ValueError("contradiction set requires at least two memories")
    first = memories[0]
    if any(
        memory.scope != first.scope
        or memory.subject != first.subject
        or memory.memory_type is not first.memory_type
        for memory in memories[1:]
    ):
        raise ValueError("contradiction members must share scope, subject, and memory type")
    hashes = tuple(sorted({memory.content_hash for memory in memories}))
    if len(hashes) < 2:
        raise ValueError("identical content is not a contradiction")
    members = tuple(sorted(memory.object_id for memory in memories))
    identifier = "contradiction-" + hash_obj(
        {"members": members, "content_hashes": hashes}
    )[:24]
    return ContradictionSet(
        contradiction_id=identifier,
        member_memory_ids=members,
        content_hashes=hashes,
        status="unresolved",
    )


def explain_temporal_conflict(contradiction: ContradictionSet) -> str:
    return (
        f"{contradiction.contradiction_id}: {len(contradiction.member_memory_ids)} source-free "
        "memory claims conflict. Embedding similarity and last-write-wins are not resolution "
        "authority; explicit authority evidence or human review is required."
    )
