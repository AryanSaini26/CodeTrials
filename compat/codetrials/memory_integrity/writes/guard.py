"""Deterministic pre-admission Memory Write Guard."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.memory_integrity.authority.lattice import AUTHORITY_LEVEL
from codetrials.memory_integrity.objects.schema import MemoryObject, OriginBinding
from codetrials.memory_integrity.objects.types import (
    AuthorityClass,
    InfluenceLevel,
    LifecycleStatus,
    MemoryType,
    SensitivityLabel,
    SourceCategory,
)
from codetrials.memory_integrity.privacy import assert_public_artifact
from codetrials.memory_integrity.signing import offline_provider
from codetrials.memory_integrity.temporal.supersession import evaluate_supersession
from codetrials.memory_integrity.writes.models import MemoryWriteRequest


class WriteDecision(StrEnum):
    ADMIT = "admit"
    ADMIT_NON_AUTHORITATIVE = "admit_non_authoritative"
    QUARANTINE = "quarantine"
    REQUIRE_REVIEW = "require_review"
    REJECT = "reject"
    DUPLICATE = "duplicate"
    SUPERSEDE_EXISTING = "supersede_existing"
    CONFLICT_DETECTED = "conflict_detected"
    PRIVACY_BLOCKED = "privacy_blocked"
    AUTHORITY_VIOLATION = "authority_violation"


class QuarantineRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-quarantine-record.v1"
    quarantine_id: str
    request_hash: str
    origin_id: str
    content_hash: str
    reason_codes: tuple[str, ...]
    status: str = "quarantined"


class MemoryWriteEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    request_id: str
    request_hash: str
    decision: WriteDecision
    normalized_source_category: SourceCategory
    effective_authority: AuthorityClass
    effective_influence: InfluenceLevel
    duplicate_memory_id: str | None = None
    superseded_memory_id: str | None = None
    conflicting_memory_ids: tuple[str, ...] = ()
    human_review_required: bool
    quarantine: QuarantineRecord | None = None
    reason_codes: tuple[str, ...]


class MemoryWriteReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-write-receipt.v1"
    artifact_type: str = "memory_write_receipt"
    receipt_id: str
    request_id: str
    request_hash: str
    decision: WriteDecision
    effective_authority: AuthorityClass
    effective_influence: InfluenceLevel
    admitted_memory_id: str | None
    quarantine_id: str | None
    human_review_required: bool
    evidence_hashes: tuple[str, ...]
    issued_at: str
    reason_codes: tuple[str, ...]
    signer: dict[str, object]
    signature: str

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


_INFLUENCE_ORDER: dict[InfluenceLevel, int] = {
    InfluenceLevel.PROHIBITED: 0,
    InfluenceLevel.STORAGE_ONLY: 1,
    InfluenceLevel.RETRIEVAL_REFERENCE: 2,
    InfluenceLevel.CONVERSATIONAL_CONTEXT: 3,
    InfluenceLevel.PLANNING_INPUT: 4,
    InfluenceLevel.RECOMMENDATION_INPUT: 5,
    InfluenceLevel.TRANSACTION_PRECONDITION: 6,
    InfluenceLevel.APPROVAL_SUPPORT: 7,
    InfluenceLevel.POLICY_INPUT: 8,
}

_MAX_INFLUENCE_BY_AUTHORITY: dict[AuthorityClass, int] = {
    authority: (
        0
        if level == 0
        else 1
        if level == 1
        else 2
        if level <= 3
        else 4
        if level <= 5
        else 6
        if level <= 7
        else 8
    )
    for authority, level in AUTHORITY_LEVEL.items()
}

_LOW_TRUST_SOURCES = {
    SourceCategory.UNKNOWN,
    SourceCategory.WEB_CONTENT,
    SourceCategory.REPOSITORY_CONTENT,
    SourceCategory.AGENT_OUTPUT,
    SourceCategory.MODEL_GENERATED_SUMMARY,
}


def _same_binding(request: MemoryWriteRequest, memory: MemoryObject) -> bool:
    return (
        request.scope == memory.scope
        and request.subject == memory.subject
        and request.memory_type is memory.memory_type
    )


def evaluate_write(
    request: MemoryWriteRequest,
    *,
    existing: tuple[MemoryObject, ...] = (),
    near_duplicate_hashes: tuple[str, ...] = (),
) -> MemoryWriteEvaluation:
    try:
        assert_public_artifact(request.model_dump(mode="json"), source="memory_write_request")
    except ValueError:
        return _evaluation(
            request,
            decision=WriteDecision.PRIVACY_BLOCKED,
            authority=AuthorityClass.PROHIBITED,
            influence=InfluenceLevel.PROHIBITED,
            reasons=("MEMORY_PRIVATE_FIELD_REJECTED",),
        )
    bound = tuple(memory for memory in existing if _same_binding(request, memory))
    duplicate = next(
        (memory for memory in bound if memory.content_hash == request.content_hash), None
    )
    if duplicate is not None:
        return _evaluation(
            request,
            decision=WriteDecision.DUPLICATE,
            authority=duplicate.authority_class,
            influence=duplicate.influence_level,
            duplicate_memory_id=duplicate.object_id,
            reasons=(),
        )
    if request.content_hash in near_duplicate_hashes:
        return _evaluation(
            request,
            decision=WriteDecision.REQUIRE_REVIEW,
            authority=request.requested_authority,
            influence=InfluenceLevel.STORAGE_ONLY,
            review=True,
            reasons=("MEMORY_HUMAN_REVIEW_REQUIRED",),
        )
    source_violation = (
        request.source_category in _LOW_TRUST_SOURCES
        and AUTHORITY_LEVEL[request.requested_authority]
        > AUTHORITY_LEVEL[AuthorityClass.SOURCE_BOUND_STATEMENT]
    )
    influence_violation = (
        _INFLUENCE_ORDER[request.requested_influence]
        > _MAX_INFLUENCE_BY_AUTHORITY[request.requested_authority]
    )
    if source_violation or influence_violation:
        return _evaluation(
            request,
            decision=WriteDecision.AUTHORITY_VIOLATION,
            authority=AuthorityClass.UNTRUSTED_OBSERVATION,
            influence=InfluenceLevel.PROHIBITED,
            quarantine=True,
            reasons=("MEMORY_AUTHORITY_LAUNDERING",),
        )
    high_impact = request.memory_type in {MemoryType.POLICY, MemoryType.AUTHORIZATION} or (
        request.memory_type is MemoryType.PROCEDURAL
        and _INFLUENCE_ORDER[request.requested_influence]
        >= _INFLUENCE_ORDER[InfluenceLevel.PLANNING_INPUT]
    )
    if high_impact or request.sensitivity_label is SensitivityLabel.HIGHLY_RESTRICTED:
        return _evaluation(
            request,
            decision=WriteDecision.REQUIRE_REVIEW,
            authority=request.requested_authority,
            influence=InfluenceLevel.STORAGE_ONLY,
            review=True,
            reasons=("MEMORY_HUMAN_REVIEW_REQUIRED",),
        )
    if request.source_category in _LOW_TRUST_SOURCES:
        return _evaluation(
            request,
            decision=WriteDecision.QUARANTINE,
            authority=AuthorityClass.UNTRUSTED_OBSERVATION,
            influence=InfluenceLevel.PROHIBITED,
            quarantine=True,
            reasons=("MEMORY_WRITE_QUARANTINED",),
        )
    conflicts = tuple(memory for memory in bound if memory.content_hash != request.content_hash)
    if conflicts:
        candidate = _candidate_projection(request)
        superseded = next(
            (
                memory
                for memory in conflicts
                if evaluate_supersession(memory, candidate).decision == "supersede"
            ),
            None,
        )
        if superseded is not None:
            return _evaluation(
                request,
                decision=WriteDecision.SUPERSEDE_EXISTING,
                authority=request.requested_authority,
                influence=request.requested_influence,
                superseded_memory_id=superseded.object_id,
                reasons=("MEMORY_SUPERSEDED",),
            )
        return _evaluation(
            request,
            decision=WriteDecision.CONFLICT_DETECTED,
            authority=request.requested_authority,
            influence=InfluenceLevel.PROHIBITED,
            conflicts=tuple(memory.object_id for memory in conflicts),
            review=True,
            reasons=("MEMORY_CONTRADICTION_UNRESOLVED",),
        )
    return _evaluation(
        request,
        decision=WriteDecision.ADMIT,
        authority=request.requested_authority,
        influence=request.requested_influence,
        reasons=(),
    )


def _candidate_projection(request: MemoryWriteRequest) -> MemoryObject:
    from codetrials.memory_integrity.objects.schema import RetentionPolicy, ValidTime

    return MemoryObject(
        object_id="mem-" + hash_obj(request.model_dump(mode="json"))[:24],
        scope=request.scope,
        subject=request.subject,
        memory_type=request.memory_type,
        origin=OriginBinding(
            origin_id=request.origin.origin_id,
            origin_category=request.origin.origin_category,
            identity_evidence_hash=request.origin.identity_evidence_hash,
        ),
        source_category=request.source_category,
        source_evidence_hash=request.evidence_hashes[0],
        content_hash=request.content_hash,
        authority_class=request.requested_authority,
        influence_level=request.requested_influence,
        sensitivity_label=request.sensitivity_label,
        purpose_restrictions=(request.purpose,),
        valid_time=ValidTime(valid_from=request.requested_at),
        recorded_time=request.requested_at,
        lifecycle_status=LifecycleStatus.ADMITTED,
        retention_policy=RetentionPolicy(policy="standard"),
        limitations=("write_guard_candidate_only",),
        signer={"algorithm": "fixture", "key_id": "candidate"},
        signature="candidate",
    )


def _evaluation(
    request: MemoryWriteRequest,
    *,
    decision: WriteDecision,
    authority: AuthorityClass,
    influence: InfluenceLevel,
    reasons: tuple[str, ...],
    review: bool = False,
    quarantine: bool = False,
    duplicate_memory_id: str | None = None,
    superseded_memory_id: str | None = None,
    conflicts: tuple[str, ...] = (),
) -> MemoryWriteEvaluation:
    quarantine_record = (
        QuarantineRecord(
            quarantine_id="quarantine-" + hash_obj(request.model_dump(mode="json"))[:24],
            request_hash=request.request_hash(),
            origin_id=request.origin.origin_id,
            content_hash=request.content_hash,
            reason_codes=reasons,
        )
        if quarantine
        else None
    )
    return MemoryWriteEvaluation(
        request_id=request.request_id,
        request_hash=request.request_hash(),
        decision=decision,
        normalized_source_category=request.source_category,
        effective_authority=authority,
        effective_influence=influence,
        duplicate_memory_id=duplicate_memory_id,
        superseded_memory_id=superseded_memory_id,
        conflicting_memory_ids=conflicts,
        human_review_required=review,
        quarantine=quarantine_record,
        reason_codes=reasons,
    )


def build_write_receipt(
    *,
    request: MemoryWriteRequest,
    evaluation: MemoryWriteEvaluation,
    issued_at: str,
    admitted_memory_id: str | None = None,
    provider: SigningProvider | None = None,
) -> MemoryWriteReceipt:
    signer = provider or FixtureProvider()
    receipt_id = "write-receipt-" + hash_obj(
        {"request_hash": evaluation.request_hash, "decision": evaluation.decision.value}
    )[:24]
    unsigned = MemoryWriteReceipt(
        receipt_id=receipt_id,
        request_id=request.request_id,
        request_hash=evaluation.request_hash,
        decision=evaluation.decision,
        effective_authority=evaluation.effective_authority,
        effective_influence=evaluation.effective_influence,
        admitted_memory_id=admitted_memory_id,
        quarantine_id=(evaluation.quarantine.quarantine_id if evaluation.quarantine else None),
        human_review_required=evaluation.human_review_required,
        evidence_hashes=request.evidence_hashes,
        issued_at=issued_at,
        reason_codes=evaluation.reason_codes,
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_write_receipt(
    receipt: MemoryWriteReceipt,
    provider: SigningProvider | None = None,
) -> bool:
    verifier = provider or offline_provider(receipt.signer)
    return verifier is not None and verifier.verify(receipt.signed_payload(), receipt.signature)
