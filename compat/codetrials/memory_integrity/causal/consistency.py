"""Causal dependencies, conflicts, safe merges, and signed consistency records."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.memory_integrity.causal.vectors import VectorRelation, VersionVector
from codetrials.memory_integrity.objects.types import AuthorityClass, MemoryType
from codetrials.memory_integrity.signing import offline_provider


class CausalDependency(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    event_id: str
    memory_id: str
    writer_id: str
    lamport_clock: int = Field(ge=0)
    version_vector: VersionVector
    depends_on_event_ids: tuple[str, ...] = ()


class CausalConflict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    conflict_id: str
    memory_id: str
    left_event_id: str
    right_event_id: str
    category: str
    authoritative: bool
    resolution: str
    reason_codes: tuple[str, ...]


class MetadataUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    memory_id: str
    writer_id: str
    version_vector: VersionVector
    limitations: tuple[str, ...] = ()
    corroboration_references: tuple[str, ...] = ()
    labels: tuple[str, ...] = ()


class MetadataMerge(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    memory_id: str
    version_vector: VersionVector
    limitations: tuple[str, ...]
    corroboration_references: tuple[str, ...]
    labels: tuple[str, ...]
    strategy: str = "deterministic_set_union"


class MonotonicState(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    policy_revision: int = Field(ge=0)
    revoked: bool = False

    def advance(self, *, policy_revision: int, revoked: bool) -> MonotonicState:
        if policy_revision < self.policy_revision:
            raise ValueError("policy revision cannot decrease")
        if self.revoked and not revoked:
            raise ValueError("revocation state cannot be cleared")
        return MonotonicState(policy_revision=policy_revision, revoked=revoked)


class ReplicationCheckpoint(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    checkpoint_id: str
    replica_id: str
    version_vector: VersionVector
    ledger_head_hash: str
    recorded_at: str


class CausalConsistencyRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "causal-consistency-record.v1"
    artifact_type: str = "memory_causal_consistency"
    record_id: str
    dependencies: tuple[CausalDependency, ...]
    conflicts: tuple[CausalConflict, ...]
    checkpoints: tuple[ReplicationCheckpoint, ...]
    monotonic_state: MonotonicState
    decision: str
    reason_codes: tuple[str, ...]
    signer: dict[str, object]
    signature: str

    @model_validator(mode="after")
    def conflict_decision_matches(self) -> CausalConsistencyRecord:
        if (
            any(conflict.authoritative for conflict in self.conflicts)
            and self.decision == "consistent"
        ):
            raise ValueError("authoritative conflicts cannot be marked consistent")
        return self

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


def detect_concurrent_write(
    *,
    memory_id: str,
    left: CausalDependency,
    right: CausalDependency,
    memory_type: MemoryType,
    authority: AuthorityClass,
) -> CausalConflict | None:
    if left.version_vector.relation(right.version_vector) is not VectorRelation.CONCURRENT:
        return None
    authoritative = memory_type in {MemoryType.POLICY, MemoryType.AUTHORIZATION} or authority in {
        AuthorityClass.SYSTEM_OF_RECORD_FACT,
        AuthorityClass.APPROVED_POLICY,
        AuthorityClass.ACTION_ELIGIBLE_FACT,
    }
    identifier = "causal-conflict-" + hash_obj(
        {"memory_id": memory_id, "left": left.event_id, "right": right.event_id}
    )[:24]
    return CausalConflict(
        conflict_id=identifier,
        memory_id=memory_id,
        left_event_id=left.event_id,
        right_event_id=right.event_id,
        category="concurrent_authoritative_write" if authoritative else "concurrent_metadata_write",
        authoritative=authoritative,
        resolution=(
            "explicit_resolution_required"
            if authoritative
            else "safe_metadata_merge_allowed"
        ),
        reason_codes=("MEMORY_CAUSAL_CONFLICT",),
    )


def merge_non_authoritative_metadata(
    left: MetadataUpdate,
    right: MetadataUpdate,
) -> MetadataMerge:
    if left.memory_id != right.memory_id:
        raise ValueError("metadata merge requires the same memory id")
    return MetadataMerge(
        memory_id=left.memory_id,
        version_vector=left.version_vector.merge(right.version_vector),
        limitations=tuple(sorted(set(left.limitations) | set(right.limitations))),
        corroboration_references=tuple(
            sorted(set(left.corroboration_references) | set(right.corroboration_references))
        ),
        labels=tuple(sorted(set(left.labels) | set(right.labels))),
    )


def build_causal_consistency_record(
    *,
    dependencies: tuple[CausalDependency, ...],
    conflicts: tuple[CausalConflict, ...],
    checkpoints: tuple[ReplicationCheckpoint, ...],
    monotonic_state: MonotonicState,
    provider: SigningProvider | None = None,
) -> CausalConsistencyRecord:
    signer = provider or FixtureProvider()
    blocking = any(conflict.authoritative for conflict in conflicts)
    decision = "conflict" if blocking else "consistent"
    record_id = "causal-record-" + hash_obj(
        {
            "dependencies": [item.model_dump(mode="json") for item in dependencies],
            "conflicts": [item.model_dump(mode="json") for item in conflicts],
            "checkpoints": [item.model_dump(mode="json") for item in checkpoints],
        }
    )[:24]
    unsigned = CausalConsistencyRecord(
        record_id=record_id,
        dependencies=dependencies,
        conflicts=conflicts,
        checkpoints=checkpoints,
        monotonic_state=monotonic_state,
        decision=decision,
        reason_codes=("MEMORY_CAUSAL_CONFLICT",) if blocking else (),
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_causal_consistency_record(
    record: CausalConsistencyRecord,
    provider: SigningProvider | None = None,
) -> bool:
    verifier = provider or offline_provider(record.signer)
    return verifier is not None and verifier.verify(record.signed_payload(), record.signature)
