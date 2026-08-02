"""Signed source-free Context Pack v1 assembly and offline verification."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.memory_integrity.retrieval.guard import RetrievalEvaluation
from codetrials.memory_integrity.retrieval.models import MemoryRetrievalRequest
from codetrials.memory_integrity.signing import offline_provider


class ContextPackEntry(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    memory_id: str
    memory_hash: str
    candidate_hash: str
    authority_class: str
    influence_level: str
    validity: str


class ContextPack(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "context-pack.v1"
    artifact_type: str = "memory_context_pack"
    context_pack_id: str
    retrieval_request_id: str
    retrieval_request_hash: str
    included: tuple[ContextPackEntry, ...]
    excluded_category_counts: dict[str, int]
    authority_classes: tuple[str, ...]
    purpose: str
    agent_id: str
    task_hash: str
    issued_at: str
    expires_at: str
    policy_hash: str
    context_hash: str
    signer: dict[str, object]
    signature: str

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


def build_context_pack(
    *,
    request: MemoryRetrievalRequest,
    evaluation: RetrievalEvaluation,
    expires_at: str,
    provider: SigningProvider | None = None,
) -> ContextPack:
    if evaluation.request_hash != request.request_hash() or evaluation.decision != "allow":
        raise ValueError("Context Pack requires a matching allowed retrieval evaluation")
    if datetime.fromisoformat(expires_at.replace("Z", "+00:00")) <= datetime.fromisoformat(
        request.requested_at.replace("Z", "+00:00")
    ):
        raise ValueError("Context Pack expiry must be after issue time")
    signer = provider or FixtureProvider()
    entries = tuple(
        ContextPackEntry(
            memory_id=item.memory_id,
            memory_hash=item.memory_hash,
            candidate_hash=item.candidate_hash,
            authority_class=item.authority_class,
            influence_level=item.influence_level,
            validity=item.validity,
        )
        for item in evaluation.included
    )
    context_hash = "sha256:" + hash_obj(
        {
            "request_hash": evaluation.request_hash,
            "included": [item.model_dump(mode="json") for item in entries],
            "policy_hash": request.policy_hash,
        }
    )
    pack_id = "context-pack-" + context_hash.removeprefix("sha256:")[:24]
    unsigned = ContextPack(
        context_pack_id=pack_id,
        retrieval_request_id=request.request_id,
        retrieval_request_hash=evaluation.request_hash,
        included=entries,
        excluded_category_counts=evaluation.excluded_category_counts,
        authority_classes=tuple(sorted({item.authority_class for item in entries})),
        purpose=request.purpose.value,
        agent_id=request.agent_id,
        task_hash=request.task_hash,
        issued_at=request.requested_at,
        expires_at=expires_at,
        policy_hash=request.policy_hash,
        context_hash=context_hash,
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_context_pack(
    pack: ContextPack,
    provider: SigningProvider | None = None,
    *,
    at: str | None = None,
) -> bool:
    verifier = provider or offline_provider(pack.signer)
    if verifier is None or not verifier.verify(pack.signed_payload(), pack.signature):
        return False
    if at is not None and (
        datetime.fromisoformat(at.replace("Z", "+00:00"))
        >= datetime.fromisoformat(pack.expires_at.replace("Z", "+00:00"))
    ):
        return False
    expected = "sha256:" + hash_obj(
        {
            "request_hash": pack.retrieval_request_hash,
            "included": [item.model_dump(mode="json") for item in pack.included],
            "policy_hash": pack.policy_hash,
        }
    )
    return pack.context_hash == expected
