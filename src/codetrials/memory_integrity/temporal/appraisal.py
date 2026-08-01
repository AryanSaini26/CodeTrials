"""Current, historical, and as-of temporal appraisal records."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.memory_integrity.objects.schema import MemoryObject
from codetrials.memory_integrity.objects.types import LifecycleStatus
from codetrials.memory_integrity.signing import offline_provider
from codetrials.memory_integrity.temporal.policy import FRESHNESS_POLICY


def _instant(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)


class RetrievalMode(StrEnum):
    CURRENT = "current"
    HISTORICAL = "historical"
    AS_OF = "as_of"


class TemporalDecision(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: str
    eligible: bool
    validity: str
    freshness: str
    lifecycle: LifecycleStatus
    evaluated_at: str
    mode: RetrievalMode
    reason_codes: tuple[str, ...]


class TemporalAppraisalRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "temporal-appraisal-record.v1"
    artifact_type: str = "memory_temporal_appraisal"
    memory_id: str
    decision: TemporalDecision
    contradiction_ids: tuple[str, ...]
    appraisal_hash: str
    signer: dict[str, object]
    signature: str

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


def evaluate_temporal(
    memory: MemoryObject,
    *,
    at: str,
    mode: RetrievalMode = RetrievalMode.CURRENT,
) -> TemporalDecision:
    point = _instant(at)
    valid_from = _instant(memory.valid_time.valid_from)
    valid_to = (
        _instant(memory.valid_time.valid_until)
        if memory.valid_time.valid_until is not None
        else None
    )
    recorded = _instant(memory.recorded_time)
    superseded = _instant(memory.superseded_at) if memory.superseded_at else None
    validity = (
        "not_yet_valid"
        if point < valid_from
        else "expired"
        if valid_to is not None and point >= valid_to
        else "superseded"
        if superseded is not None and point >= superseded
        else "valid"
    )
    stale = point - recorded > FRESHNESS_POLICY[memory.memory_type]
    freshness = "stale" if stale else "fresh"
    lifecycle_blocked = memory.lifecycle_status in {
        LifecycleStatus.QUARANTINED,
        LifecycleStatus.DISPUTED,
        LifecycleStatus.REVOKED,
        LifecycleStatus.TOMBSTONED,
        LifecycleStatus.DELETION_PENDING,
        LifecycleStatus.DELETED,
        LifecycleStatus.DELETION_UNVERIFIED,
    }
    temporally_visible = recorded <= point and validity == "valid"
    eligible = (
        True
        if mode is RetrievalMode.HISTORICAL
        else temporally_visible and not lifecycle_blocked and not stale
    )
    reasons: list[str] = []
    if validity == "not_yet_valid" or recorded > point:
        reasons.append("MEMORY_NOT_YET_VALID")
    elif validity == "expired":
        reasons.append("MEMORY_EXPIRED")
    elif validity == "superseded":
        reasons.append("MEMORY_SUPERSEDED")
    if stale:
        reasons.append("MEMORY_STALE")
    if lifecycle_blocked:
        reasons.append("MEMORY_RETRIEVAL_DENIED")
    return TemporalDecision(
        status="eligible" if eligible else "ineligible",
        eligible=eligible,
        validity=validity,
        freshness=freshness,
        lifecycle=memory.lifecycle_status,
        evaluated_at=at,
        mode=mode,
        reason_codes=tuple(reasons),
    )


def build_temporal_appraisal(
    *,
    memory: MemoryObject,
    at: str,
    mode: RetrievalMode = RetrievalMode.CURRENT,
    contradiction_ids: tuple[str, ...] = (),
    provider: SigningProvider | None = None,
) -> TemporalAppraisalRecord:
    from codetrials.exchange.common import hash_obj

    signer = provider or FixtureProvider()
    decision = evaluate_temporal(memory, at=at, mode=mode)
    appraisal_hash = "sha256:" + hash_obj(
        {
            "memory_id": memory.object_id,
            "decision": decision.model_dump(mode="json"),
            "contradiction_ids": contradiction_ids,
        }
    )
    unsigned = TemporalAppraisalRecord(
        memory_id=memory.object_id,
        decision=decision,
        contradiction_ids=contradiction_ids,
        appraisal_hash=appraisal_hash,
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_temporal_appraisal(
    record: TemporalAppraisalRecord,
    provider: SigningProvider | None = None,
) -> bool:
    verifier = provider or offline_provider(record.signer)
    return verifier is not None and verifier.verify(record.signed_payload(), record.signature)
