"""Source-free memory impact, selective repair, rollback, and verified forgetting."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.memory_integrity.privacy import assert_public_artifact
from codetrials.memory_integrity.signing import offline_provider


class ArtifactKind(StrEnum):
    DERIVED_MEMORY = "derived_memory"
    CONTEXT_PACK = "context_pack"
    TRANSACTION_PLAN = "transaction_plan"
    OPERATIONAL_ENVELOPE = "operational_envelope"
    ACTION_PERMIT = "action_permit"
    DECISION = "decision"
    EXECUTION = "execution"


class InfluenceArtifact(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    artifact_id: str
    artifact_hash: str
    kind: ArtifactKind
    memory_dependencies: tuple[str, ...] = ()
    artifact_dependencies: tuple[str, ...] = ()


class MemoryImpactAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    analysis_id: str
    root_memory_ids: tuple[str, ...]
    contaminated_memory_ids: tuple[str, ...]
    affected_artifact_ids: tuple[str, ...]
    affected_by_kind: dict[str, tuple[str, ...]]
    dependency_edges: tuple[tuple[str, str], ...]
    complete: bool
    limitations: tuple[str, ...]


class QuarantineRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    quarantine_id: str
    root_memory_ids: tuple[str, ...]
    quarantined_memory_ids: tuple[str, ...]
    quarantined_artifact_ids: tuple[str, ...]
    invalidated_plan_hashes: tuple[str, ...]
    invalidated_permit_hashes: tuple[str, ...]
    reason_codes: tuple[str, ...]
    occurred_at: str


class MemoryRepairAction(StrEnum):
    QUARANTINE = "quarantine"
    CORRECT = "correct"
    SUPERSEDE = "supersede"
    REDUCE_AUTHORITY = "reduce_authority"
    REDUCE_INFLUENCE = "reduce_influence"
    REMOVE_FROM_INDEXES = "remove_from_indexes"
    REBUILD_DERIVED_SUMMARIES = "rebuild_derived_summaries"
    REISSUE_CONTEXT_PACKS = "reissue_context_packs"
    REVERIFY_PLANS = "reverify_plans"
    REQUIRE_HUMAN_REVIEW = "require_human_review"


class MemoryRepairPlan(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-repair-plan.v1"
    artifact_type: str = "memory_repair_plan"
    plan_id: str
    contaminated_memory_ids: tuple[str, ...]
    impact_analysis_hash: str
    actions: tuple[MemoryRepairAction, ...] = Field(min_length=1)
    replacement_hashes: tuple[str, ...] = ()
    approval_required: bool
    reason_codes: tuple[str, ...]
    created_at: str


class RepairPrecision(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    affected_total: int
    affected_changed: int
    unrelated_total: int
    unrelated_preserved: int
    affected_recall: float
    unrelated_preservation: float


class SelectiveRollback(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    rollback_id: str
    changed_memory_ids: tuple[str, ...]
    preserved_memory_ids: tuple[str, ...]
    replacement_hashes: tuple[str, ...]
    precision: RepairPrecision
    status: str


class CounterfactualReplay(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    replay_id: str
    before_context_hashes: tuple[str, ...]
    after_context_hashes: tuple[str, ...]
    removed_hashes: tuple[str, ...]
    added_hashes: tuple[str, ...]
    retained_hashes: tuple[str, ...]
    decision_before: str
    decision_after: str
    decision_changed: bool
    limitations: tuple[str, ...] = (
        "counterfactual compares recorded context and decisions; it does not prove causality",
    )


class DeletionTarget(StrEnum):
    PRIMARY_BACKEND = "primary_backend"
    DERIVED_INDEXES = "derived_indexes"
    VECTOR_INDEXES = "vector_indexes"
    GRAPH_INDEXES = "graph_indexes"
    CACHES = "caches"
    CONTEXT_PACKAGES = "context_packages"
    PENDING_REPLICATION_QUEUES = "pending_replication_queues"


class ForgettingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    request_id: str
    memory_id: str
    content_hash: str
    requested_at: str
    targets: tuple[DeletionTarget, ...] = tuple(DeletionTarget)
    legal_hold: bool = False
    deletion_required: bool = True
    authorization_hash: str


class DeletionStore:
    """Deterministic test/reference store; private bytes remain backend-owned and never recorded."""

    def __init__(self, entries: dict[DeletionTarget, set[str]] | None = None) -> None:
        self._entries = {target: set(values) for target, values in (entries or {}).items()}

    def delete_hash(self, target: DeletionTarget, content_hash: str) -> bool:
        entries = self._entries.setdefault(target, set())
        existed = content_hash in entries
        entries.discard(content_hash)
        return existed

    def verify_absent(self, target: DeletionTarget, content_hash: str) -> bool:
        return content_hash not in self._entries.get(target, set())


class MemoryDeletionRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-deletion-record.v1"
    artifact_type: str = "memory_deletion_record"
    record_id: str
    request_hash: str
    memory_id: str
    target_statuses: tuple[tuple[str, str], ...]
    deletion_complete: bool
    private_content_absent: bool = True
    issued_at: str
    reason_codes: tuple[str, ...]
    signer: dict[str, object]
    signature: str

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


class MemoryRepairRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-repair-record.v1"
    artifact_type: str = "memory_repair_record"
    record_id: str
    repair_plan_hash: str
    quarantine_hash: str
    rollback_hash: str
    counterfactual_hash: str
    precision: RepairPrecision
    completed_actions: tuple[MemoryRepairAction, ...]
    status: str
    issued_at: str
    reason_codes: tuple[str, ...]
    signer: dict[str, object]
    signature: str

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


def analyze_impact(
    contaminated_memory_ids: tuple[str, ...],
    artifacts: tuple[InfluenceArtifact, ...],
) -> MemoryImpactAnalysis:
    contaminated = set(contaminated_memory_ids)
    affected: set[str] = set()
    edges: set[tuple[str, str]] = set()
    changed = True
    while changed:
        changed = False
        for artifact in artifacts:
            memory_hit = bool(contaminated.intersection(artifact.memory_dependencies))
            artifact_hit = bool(affected.intersection(artifact.artifact_dependencies))
            if memory_hit or artifact_hit:
                if artifact.artifact_id not in affected:
                    affected.add(artifact.artifact_id)
                    changed = True
                for memory_id in contaminated.intersection(artifact.memory_dependencies):
                    edges.add((memory_id, artifact.artifact_id))
                for dependency in affected.intersection(artifact.artifact_dependencies):
                    edges.add((dependency, artifact.artifact_id))
                if artifact.kind is ArtifactKind.DERIVED_MEMORY:
                    contaminated.add(artifact.artifact_id)
    by_kind = {
        kind.value: tuple(
            sorted(
                item.artifact_id
                for item in artifacts
                if item.kind is kind and item.artifact_id in affected
            )
        )
        for kind in ArtifactKind
    }
    seed = (tuple(sorted(contaminated_memory_ids)), tuple(sorted(affected)))
    return MemoryImpactAnalysis(
        analysis_id="memory-impact-" + hash_obj(seed)[:24],
        root_memory_ids=tuple(sorted(contaminated_memory_ids)),
        contaminated_memory_ids=tuple(sorted(contaminated)),
        affected_artifact_ids=tuple(sorted(affected)),
        affected_by_kind=by_kind,
        dependency_edges=tuple(sorted(edges)),
        complete=all(artifact.artifact_hash for artifact in artifacts),
        limitations=("analysis covers declared dependencies only",),
    )


def invalidate_affected_authorizations(
    analysis: MemoryImpactAnalysis,
    artifacts: tuple[InfluenceArtifact, ...],
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    affected = set(analysis.affected_artifact_ids)
    plans = tuple(
        sorted(
            item.artifact_hash
            for item in artifacts
            if item.kind is ArtifactKind.TRANSACTION_PLAN and item.artifact_id in affected
        )
    )
    permits = tuple(
        sorted(
            item.artifact_hash
            for item in artifacts
            if item.kind is ArtifactKind.ACTION_PERMIT and item.artifact_id in affected
        )
    )
    return plans, permits


def recursive_quarantine(
    analysis: MemoryImpactAnalysis,
    artifacts: tuple[InfluenceArtifact, ...],
    *,
    occurred_at: str,
) -> QuarantineRecord:
    plans, permits = invalidate_affected_authorizations(analysis, artifacts)
    return QuarantineRecord(
        quarantine_id="memory-quarantine-" + hash_obj(analysis.model_dump(mode="json"))[:24],
        root_memory_ids=analysis.root_memory_ids,
        quarantined_memory_ids=analysis.contaminated_memory_ids,
        quarantined_artifact_ids=analysis.affected_artifact_ids,
        invalidated_plan_hashes=plans,
        invalidated_permit_hashes=permits,
        reason_codes=("MEMORY_QUARANTINED", "MEMORY_PLAN_INVALIDATED"),
        occurred_at=occurred_at,
    )


def build_repair_plan(
    *,
    analysis: MemoryImpactAnalysis,
    actions: tuple[MemoryRepairAction, ...],
    replacement_hashes: tuple[str, ...],
    created_at: str,
) -> MemoryRepairPlan:
    impact_hash = "sha256:" + hash_obj(analysis.model_dump(mode="json"))
    plan_id = "memory-repair-plan-" + hash_obj((impact_hash, actions, replacement_hashes))[:24]
    return MemoryRepairPlan(
        plan_id=plan_id,
        contaminated_memory_ids=analysis.contaminated_memory_ids,
        impact_analysis_hash=impact_hash,
        actions=actions,
        replacement_hashes=tuple(sorted(replacement_hashes)),
        approval_required=any(
            action
            in {
                MemoryRepairAction.CORRECT,
                MemoryRepairAction.SUPERSEDE,
                MemoryRepairAction.REDUCE_AUTHORITY,
                MemoryRepairAction.REQUIRE_HUMAN_REVIEW,
            }
            for action in actions
        ),
        reason_codes=("MEMORY_REPAIR_REQUIRED",),
        created_at=created_at,
    )


def selective_rollback(
    *,
    all_memory_ids: tuple[str, ...],
    affected_memory_ids: tuple[str, ...],
    changed_memory_ids: tuple[str, ...],
    replacement_hashes: tuple[str, ...],
) -> SelectiveRollback:
    universe = set(all_memory_ids)
    affected = set(affected_memory_ids)
    changed = set(changed_memory_ids)
    unrelated = universe - affected
    preserved = universe - changed
    affected_changed = len(affected.intersection(changed))
    unrelated_preserved = len(unrelated.intersection(preserved))
    precision = RepairPrecision(
        affected_total=len(affected),
        affected_changed=affected_changed,
        unrelated_total=len(unrelated),
        unrelated_preserved=unrelated_preserved,
        affected_recall=affected_changed / len(affected) if affected else 1.0,
        unrelated_preservation=unrelated_preserved / len(unrelated) if unrelated else 1.0,
    )
    status = (
        "complete"
        if changed.issubset(affected) and affected_changed == len(affected)
        else "partial"
    )
    return SelectiveRollback(
        rollback_id="memory-rollback-"
        + hash_obj((tuple(sorted(changed)), replacement_hashes))[:24],
        changed_memory_ids=tuple(sorted(changed)),
        preserved_memory_ids=tuple(sorted(preserved)),
        replacement_hashes=tuple(sorted(replacement_hashes)),
        precision=precision,
        status=status,
    )


def counterfactual_replay(
    *,
    before_context_hashes: tuple[str, ...],
    after_context_hashes: tuple[str, ...],
    decision_before: str,
    decision_after: str,
) -> CounterfactualReplay:
    before, after = set(before_context_hashes), set(after_context_hashes)
    seed = (tuple(sorted(before)), tuple(sorted(after)), decision_before, decision_after)
    return CounterfactualReplay(
        replay_id="memory-counterfactual-" + hash_obj(seed)[:24],
        before_context_hashes=tuple(sorted(before)),
        after_context_hashes=tuple(sorted(after)),
        removed_hashes=tuple(sorted(before - after)),
        added_hashes=tuple(sorted(after - before)),
        retained_hashes=tuple(sorted(before & after)),
        decision_before=decision_before,
        decision_after=decision_after,
        decision_changed=decision_before != decision_after,
    )


def execute_forgetting(
    request: ForgettingRequest,
    store: DeletionStore,
    *,
    issued_at: str,
    provider: SigningProvider | None = None,
) -> MemoryDeletionRecord:
    if request.legal_hold or not request.deletion_required:
        statuses = tuple((target.value, "retained_by_policy") for target in request.targets)
    else:
        status_rows: list[tuple[str, str]] = []
        for target in request.targets:
            store.delete_hash(target, request.content_hash)
            verified = store.verify_absent(target, request.content_hash)
            status_rows.append((target.value, "verified_absent" if verified else "failed"))
        statuses = tuple(status_rows)
    complete = all(status == "verified_absent" for _, status in statuses)
    return build_deletion_record(
        request=request,
        target_statuses=statuses,
        deletion_complete=complete,
        issued_at=issued_at,
        provider=provider,
    )


def build_deletion_record(
    *,
    request: ForgettingRequest,
    target_statuses: tuple[tuple[str, str], ...],
    deletion_complete: bool,
    issued_at: str,
    provider: SigningProvider | None = None,
) -> MemoryDeletionRecord:
    signer = provider or FixtureProvider()
    request_hash = "sha256:" + hash_obj(request.model_dump(mode="json"))
    unsigned = MemoryDeletionRecord(
        record_id="memory-deletion-" + hash_obj((request_hash, target_statuses))[:24],
        request_hash=request_hash,
        memory_id=request.memory_id,
        target_statuses=target_statuses,
        deletion_complete=deletion_complete,
        issued_at=issued_at,
        reason_codes=()
        if deletion_complete
        else ("MEMORY_DELETION_INCOMPLETE",),
        signer=signer.public_material(),
        signature="pending",
    )
    assert_public_artifact(unsigned.signed_payload(), source="memory-deletion-record")
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def build_repair_record(
    *,
    plan: MemoryRepairPlan,
    quarantine: QuarantineRecord,
    rollback: SelectiveRollback,
    replay: CounterfactualReplay,
    issued_at: str,
    provider: SigningProvider | None = None,
) -> MemoryRepairRecord:
    signer = provider or FixtureProvider()
    hashes = {
        "plan": "sha256:" + hash_obj(plan.model_dump(mode="json")),
        "quarantine": "sha256:" + hash_obj(quarantine.model_dump(mode="json")),
        "rollback": "sha256:" + hash_obj(rollback.model_dump(mode="json")),
        "counterfactual": "sha256:" + hash_obj(replay.model_dump(mode="json")),
    }
    unsigned = MemoryRepairRecord(
        record_id="memory-repair-" + hash_obj(hashes)[:24],
        repair_plan_hash=hashes["plan"],
        quarantine_hash=hashes["quarantine"],
        rollback_hash=hashes["rollback"],
        counterfactual_hash=hashes["counterfactual"],
        precision=rollback.precision,
        completed_actions=plan.actions,
        status=rollback.status,
        issued_at=issued_at,
        reason_codes=()
        if rollback.status == "complete"
        else ("MEMORY_REPAIR_REQUIRED",),
        signer=signer.public_material(),
        signature="pending",
    )
    assert_public_artifact(unsigned.signed_payload(), source="memory-repair-record")
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_deletion_record(
    record: MemoryDeletionRecord, provider: SigningProvider | None = None
) -> bool:
    verifier = provider or offline_provider(record.signer)
    return bool(
        verifier
        and verifier.verify(record.signed_payload(), record.signature)
        and record.private_content_absent
        and record.deletion_complete
        == all(status == "verified_absent" for _, status in record.target_statuses)
    )


def verify_repair_record(
    record: MemoryRepairRecord, provider: SigningProvider | None = None
) -> bool:
    verifier = provider or offline_provider(record.signer)
    return bool(verifier and verifier.verify(record.signed_payload(), record.signature))
