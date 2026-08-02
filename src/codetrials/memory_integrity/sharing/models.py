"""Shared-memory grants, narrowed delegation, and provenance-preserving consolidation."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.memory_integrity.objects.schema import MemoryObject
from codetrials.memory_integrity.objects.types import (
    InfluenceLevel,
    MemoryType,
    PurposeCategory,
)
from codetrials.memory_integrity.signing import offline_provider

_INFLUENCE_ORDER = {item: index for index, item in enumerate(InfluenceLevel)}


class SharedMemoryGrant(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "shared-memory-grant.v1"
    grant_id: str
    source_tenant_id: str
    source_scope_id: str
    recipient_agent_id: str
    recipient_identity_hash: str
    allowed_memory_types: tuple[MemoryType, ...] = Field(min_length=1)
    allowed_purposes: tuple[PurposeCategory, ...] = Field(min_length=1)
    maximum_influence: InfluenceLevel
    expires_at: str
    revoked_at: str | None = None


class SharedMemoryView(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    grant_id: str
    memory_id: str
    recipient_agent_id: str
    authority_class: str
    effective_influence: InfluenceLevel
    purpose: PurposeCategory
    origin_ids: tuple[str, ...]


class ConsolidatedMemory(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    consolidation_id: str
    source_memory_ids: tuple[str, ...]
    source_origin_ids: tuple[str, ...]
    authority_labels: tuple[str, ...]
    conflict_memory_ids: tuple[str, ...]
    validity_intervals: tuple[tuple[str, str | None], ...]
    limitations: tuple[str, ...]


class MemorySharingReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-sharing-receipt.v1"
    artifact_type: str = "memory_sharing_receipt"
    receipt_id: str
    grant_id: str
    memory_id: str
    recipient_agent_id: str
    authority_class: str
    effective_influence: InfluenceLevel
    purpose: PurposeCategory
    issued_at: str
    reason_codes: tuple[str, ...]
    signer: dict[str, object]
    signature: str

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


def delegate_memory(
    memory: MemoryObject,
    grant: SharedMemoryGrant,
    *,
    purpose: PurposeCategory,
    at: str,
) -> SharedMemoryView:
    point = datetime.fromisoformat(at.replace("Z", "+00:00"))
    expires = datetime.fromisoformat(grant.expires_at.replace("Z", "+00:00"))
    revoked = (
        datetime.fromisoformat(grant.revoked_at.replace("Z", "+00:00"))
        if grant.revoked_at
        else None
    )
    if point >= expires or (revoked is not None and point >= revoked):
        raise ValueError("shared-memory grant is expired or revoked")
    source_scope_mismatch = (
        memory.scope.tenant_id != grant.source_tenant_id
        or memory.scope.scope_id != grant.source_scope_id
    )
    if source_scope_mismatch:
        raise ValueError("shared-memory source scope mismatch")
    grant_disallows_request = (
        memory.memory_type not in grant.allowed_memory_types
        or purpose not in grant.allowed_purposes
    )
    if grant_disallows_request:
        raise ValueError("shared-memory grant does not allow type or purpose")
    effective = min(
        (memory.influence_level, grant.maximum_influence),
        key=lambda item: _INFLUENCE_ORDER[item],
    )
    return SharedMemoryView(
        grant_id=grant.grant_id,
        memory_id=memory.object_id,
        recipient_agent_id=grant.recipient_agent_id,
        authority_class=memory.authority_class.value,
        effective_influence=effective,
        purpose=purpose,
        origin_ids=(memory.origin.origin_id,),
    )


def consolidate_memories(
    memories: tuple[MemoryObject, ...],
    *,
    conflict_memory_ids: tuple[str, ...] = (),
) -> ConsolidatedMemory:
    if not memories:
        raise ValueError("consolidation requires at least one memory")
    source_ids = tuple(sorted(memory.object_id for memory in memories))
    return ConsolidatedMemory(
        consolidation_id="consolidation-" + hash_obj(source_ids)[:24],
        source_memory_ids=source_ids,
        source_origin_ids=tuple(sorted({memory.origin.origin_id for memory in memories})),
        authority_labels=tuple(sorted({memory.authority_class.value for memory in memories})),
        conflict_memory_ids=tuple(sorted(set(conflict_memory_ids))),
        validity_intervals=tuple(
            sorted(
                (
                    (memory.valid_time.valid_from, memory.valid_time.valid_until)
                    for memory in memories
                ),
                key=lambda interval: (interval[0], interval[1] or ""),
            )
        ),
        limitations=("consolidation_does_not_elevate_authority",),
    )


def build_sharing_receipt(
    *,
    view: SharedMemoryView,
    issued_at: str,
    reason_codes: tuple[str, ...] = (),
    provider: SigningProvider | None = None,
) -> MemorySharingReceipt:
    signer = provider or FixtureProvider()
    receipt_id = "sharing-receipt-" + hash_obj(view.model_dump(mode="json"))[:24]
    unsigned = MemorySharingReceipt(
        receipt_id=receipt_id,
        grant_id=view.grant_id,
        memory_id=view.memory_id,
        recipient_agent_id=view.recipient_agent_id,
        authority_class=view.authority_class,
        effective_influence=view.effective_influence,
        purpose=view.purpose,
        issued_at=issued_at,
        reason_codes=reason_codes,
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_sharing_receipt(
    receipt: MemorySharingReceipt,
    provider: SigningProvider | None = None,
) -> bool:
    verifier = provider or offline_provider(receipt.signer)
    return verifier is not None and verifier.verify(receipt.signed_payload(), receipt.signature)
