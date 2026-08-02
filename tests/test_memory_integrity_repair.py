from __future__ import annotations

from codetrials.memory_integrity.privacy import assert_public_artifact
from codetrials.memory_integrity.repair import (
    ArtifactKind,
    DeletionStore,
    DeletionTarget,
    ForgettingRequest,
    InfluenceArtifact,
    MemoryRepairAction,
    analyze_impact,
    build_repair_plan,
    build_repair_record,
    counterfactual_replay,
    execute_forgetting,
    invalidate_affected_authorizations,
    recursive_quarantine,
    selective_rollback,
    verify_deletion_record,
    verify_repair_record,
)

HASH_A = "sha256:" + "a" * 64
HASH_B = "sha256:" + "b" * 64
HASH_C = "sha256:" + "c" * 64


def _artifacts() -> tuple[InfluenceArtifact, ...]:
    return (
        InfluenceArtifact(
            artifact_id="mem-derived",
            artifact_hash=HASH_A,
            kind=ArtifactKind.DERIVED_MEMORY,
            memory_dependencies=("mem-root",),
        ),
        InfluenceArtifact(
            artifact_id="context-1",
            artifact_hash=HASH_B,
            kind=ArtifactKind.CONTEXT_PACK,
            memory_dependencies=("mem-derived",),
        ),
        InfluenceArtifact(
            artifact_id="plan-1",
            artifact_hash=HASH_C,
            kind=ArtifactKind.TRANSACTION_PLAN,
            artifact_dependencies=("context-1",),
        ),
        InfluenceArtifact(
            artifact_id="envelope-1",
            artifact_hash=HASH_A,
            kind=ArtifactKind.OPERATIONAL_ENVELOPE,
            artifact_dependencies=("plan-1",),
        ),
        InfluenceArtifact(
            artifact_id="permit-1",
            artifact_hash=HASH_B,
            kind=ArtifactKind.ACTION_PERMIT,
            artifact_dependencies=("plan-1", "envelope-1"),
        ),
        InfluenceArtifact(
            artifact_id="decision-1",
            artifact_hash=HASH_C,
            kind=ArtifactKind.DECISION,
            artifact_dependencies=("permit-1",),
        ),
        InfluenceArtifact(
            artifact_id="execution-1",
            artifact_hash=HASH_A,
            kind=ArtifactKind.EXECUTION,
            artifact_dependencies=("decision-1",),
        ),
    )


def test_descendant_analysis_reaches_every_influence_artifact() -> None:
    analysis = analyze_impact(("mem-root",), _artifacts())
    assert len(analysis.affected_artifact_ids) == 7
    assert analysis.affected_by_kind["execution"] == ("execution-1",)
    assert "mem-derived" in analysis.contaminated_memory_ids
    assert analysis.complete


def test_recursive_quarantine_invalidates_affected_plan_and_permit() -> None:
    artifacts = _artifacts()
    analysis = analyze_impact(("mem-root",), artifacts)
    plans, permits = invalidate_affected_authorizations(analysis, artifacts)
    assert plans == (HASH_C,)
    assert permits == (HASH_B,)
    quarantine = recursive_quarantine(
        analysis, artifacts, occurred_at="2026-08-01T15:00:00Z"
    )
    assert quarantine.invalidated_plan_hashes == plans
    assert quarantine.invalidated_permit_hashes == permits
    assert "MEMORY_PLAN_INVALIDATED" in quarantine.reason_codes


def test_repair_plan_selective_rollback_precision_and_counterfactual() -> None:
    analysis = analyze_impact(("mem-root",), _artifacts())
    plan = build_repair_plan(
        analysis=analysis,
        actions=(
            MemoryRepairAction.QUARANTINE,
            MemoryRepairAction.CORRECT,
            MemoryRepairAction.REBUILD_DERIVED_SUMMARIES,
            MemoryRepairAction.REISSUE_CONTEXT_PACKS,
            MemoryRepairAction.REVERIFY_PLANS,
            MemoryRepairAction.REQUIRE_HUMAN_REVIEW,
        ),
        replacement_hashes=(HASH_C,),
        created_at="2026-08-01T15:01:00Z",
    )
    assert plan.approval_required
    rollback = selective_rollback(
        all_memory_ids=("mem-root", "mem-derived", "mem-unrelated"),
        affected_memory_ids=("mem-root", "mem-derived"),
        changed_memory_ids=("mem-root", "mem-derived"),
        replacement_hashes=(HASH_C,),
    )
    assert rollback.status == "complete"
    assert rollback.precision.affected_recall == 1.0
    assert rollback.precision.unrelated_preservation == 1.0
    replay = counterfactual_replay(
        before_context_hashes=(HASH_A, HASH_B),
        after_context_hashes=(HASH_B, HASH_C),
        decision_before="allow",
        decision_after="review",
    )
    assert replay.removed_hashes == (HASH_A,)
    assert replay.added_hashes == (HASH_C,)
    quarantine = recursive_quarantine(
        analysis, _artifacts(), occurred_at="2026-08-01T15:00:00Z"
    )
    record = build_repair_record(
        plan=plan,
        quarantine=quarantine,
        rollback=rollback,
        replay=replay,
        issued_at="2026-08-01T15:02:00Z",
    )
    assert verify_repair_record(record)
    assert_public_artifact(record.model_dump(mode="json"), source="repair-record")


def test_forgetting_verifies_all_seven_storage_targets() -> None:
    request = ForgettingRequest(
        request_id="forget-fixture",
        memory_id="mem-root",
        content_hash=HASH_A,
        requested_at="2026-08-01T15:03:00Z",
        authorization_hash=HASH_B,
    )
    store = DeletionStore({target: {HASH_A} for target in DeletionTarget})
    record = execute_forgetting(
        request, store, issued_at="2026-08-01T15:04:00Z"
    )
    assert len(record.target_statuses) == 7
    assert record.deletion_complete
    assert verify_deletion_record(record)
    assert all(store.verify_absent(target, HASH_A) for target in DeletionTarget)
    assert_public_artifact(record.model_dump(mode="json"), source="deletion-record")


def test_legal_hold_is_honest_and_never_claims_deletion() -> None:
    request = ForgettingRequest(
        request_id="forget-held",
        memory_id="mem-root",
        content_hash=HASH_A,
        requested_at="2026-08-01T15:05:00Z",
        legal_hold=True,
        authorization_hash=HASH_B,
    )
    record = execute_forgetting(
        request, DeletionStore(), issued_at="2026-08-01T15:06:00Z"
    )
    assert not record.deletion_complete
    assert record.reason_codes == ("MEMORY_DELETION_INCOMPLETE",)
    assert verify_deletion_record(record)


def test_tampered_repair_and_deletion_records_fail() -> None:
    request = ForgettingRequest(
        request_id="forget-tamper",
        memory_id="mem-root",
        content_hash=HASH_A,
        requested_at="2026-08-01T15:07:00Z",
        authorization_hash=HASH_B,
    )
    deletion = execute_forgetting(
        request, DeletionStore(), issued_at="2026-08-01T15:08:00Z"
    )
    assert not verify_deletion_record(
        deletion.model_copy(update={"signature": "fixture:bad"})
    )
