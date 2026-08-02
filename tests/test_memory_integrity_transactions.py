from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.memory_integrity.causal import VersionVector
from codetrials.memory_integrity.objects import (
    OriginBinding,
    RetentionPolicy,
    ValidTime,
    build_memory_object,
)
from codetrials.memory_integrity.objects.scopes import ScopeBinding, SubjectBinding
from codetrials.memory_integrity.objects.types import (
    AuthorityClass,
    InfluenceLevel,
    LifecycleStatus,
    MemoryType,
    PurposeCategory,
    SensitivityLabel,
    SourceCategory,
)
from codetrials.memory_integrity.sharing import (
    SharedMemoryGrant,
    build_sharing_receipt,
    consolidate_memories,
    delegate_memory,
    verify_sharing_receipt,
)
from codetrials.memory_integrity.transactions import (
    CompareAndSet,
    TransactionPrecondition,
    build_snapshot,
    build_transaction,
    evaluate_compare_and_set,
    guarantees_for_backend,
    record_in_transaction_journal,
    verify_transaction_receipt,
)
from codetrials.memory_integrity.transactions.models import build_transaction_receipt
from codetrials.transactions.journal import verify_journal

HASH_A = "sha256:" + "a" * 64
HASH_B = "sha256:" + "b" * 64


def _memory(digit: str):  # type: ignore[no-untyped-def]
    return build_memory_object(
        scope=ScopeBinding(scope_id="scope-fixture", tenant_id="tenant-fixture"),
        subject=SubjectBinding(
            subject_id="subject-agent",
            identity_evidence_hash=HASH_A,
            subject_category="coding_agent",
        ),
        memory_type=MemoryType.PROCEDURAL,
        origin=OriginBinding(
            origin_id="origin-" + digit * 16,
            origin_category="fixture",
            identity_evidence_hash=HASH_A,
        ),
        source_category=SourceCategory.HUMAN_DIRECT_STATEMENT,
        source_evidence_hash=HASH_A,
        content_hash="sha256:" + digit * 64,
        authority_class=AuthorityClass.REVIEWED_PROCEDURE,
        influence_level=InfluenceLevel.PLANNING_INPUT,
        sensitivity_label=SensitivityLabel.INTERNAL,
        purpose_restrictions=(PurposeCategory.SOFTWARE_CHANGE_PLANNING,),
        valid_time=ValidTime(valid_from="2026-08-01T12:00:00Z"),
        recorded_time="2026-08-01T12:00:01Z",
        lifecycle_status=LifecycleStatus.ADMITTED,
        retention_policy=RetentionPolicy(policy="standard"),
        limitations=("truth_not_established",),
    )


def test_snapshot_read_sets_cas_preconditions_and_honest_guarantees(tmp_path: Path) -> None:
    memory = _memory("1")
    snapshot = build_snapshot(
        (memory,),
        captured_at="2026-08-01T12:05:00Z",
        version_vector=VersionVector().increment("writer-a"),
    )
    cas = CompareAndSet(
        memory_id=memory.object_id,
        expected_version_hash=memory.digest(),
        proposed_write_hash=HASH_B,
    )
    assert evaluate_compare_and_set(cas, memory.digest())
    guarantees = guarantees_for_backend(
        "fixture", snapshot_reads=True, compare_and_set=True, atomic_ledger_and_index=False
    )
    assert guarantees.guarantee == "conditional"
    assert guarantees.limitations == ("ledger_index_atomicity_not_provided",)
    transaction = build_transaction(
        snapshot=snapshot,
        read_set=((memory.object_id, memory.digest()),),
        write_set=(HASH_B,),
        compare_and_set=(cas,),
        preconditions=(
            TransactionPrecondition(
                precondition_id="precondition-fixture",
                category="snapshot_unchanged",
                expected_hash=memory.digest(),
                observed_hash=memory.digest(),
            ),
        ),
        task_or_plan_hash=HASH_A,
        journal_transaction_id="journal-memory-fixture",
        guarantees=guarantees,
    )
    events = record_in_transaction_journal(
        transaction,
        journal_path=tmp_path / "transaction.jsonl",
        occurred_at="2026-08-01T12:05:01Z",
    )
    assert verify_journal(list(events)).valid
    receipt = build_transaction_receipt(
        transaction=transaction, journal_events=events, issued_at="2026-08-01T12:05:02Z"
    )
    assert verify_transaction_receipt(receipt)
    assert not verify_transaction_receipt(
        receipt.model_copy(update={"signature": "fixture:bad"})
    )


def test_failed_precondition_aborts_transaction() -> None:
    memory = _memory("1")
    snapshot = build_snapshot(
        (memory,), captured_at="2026-08-01T12:05:00Z", version_vector=VersionVector()
    )
    transaction = build_transaction(
        snapshot=snapshot,
        read_set=(),
        write_set=(HASH_B,),
        compare_and_set=(),
        preconditions=(
            TransactionPrecondition(
                precondition_id="failed",
                category="expected_version",
                expected_hash=HASH_A,
                observed_hash=HASH_B,
            ),
        ),
        task_or_plan_hash=HASH_A,
        journal_transaction_id="journal-memory-fixture",
        guarantees=guarantees_for_backend(
            "unsupported",
            snapshot_reads=False,
            compare_and_set=False,
            atomic_ledger_and_index=False,
        ),
    )
    assert transaction.status.value == "preconditions_failed"
    assert transaction.guarantees.guarantee == "best_effort"


def test_grant_narrows_influence_and_revocation_fails_closed() -> None:
    memory = _memory("1")
    grant = SharedMemoryGrant(
        grant_id="grant-fixture",
        source_tenant_id=memory.scope.tenant_id,
        source_scope_id=memory.scope.scope_id,
        recipient_agent_id="recipient-agent",
        recipient_identity_hash=HASH_A,
        allowed_memory_types=(MemoryType.PROCEDURAL,),
        allowed_purposes=(PurposeCategory.SOFTWARE_CHANGE_PLANNING,),
        maximum_influence=InfluenceLevel.RETRIEVAL_REFERENCE,
        expires_at="2026-08-02T12:00:00Z",
    )
    view = delegate_memory(
        memory,
        grant,
        purpose=PurposeCategory.SOFTWARE_CHANGE_PLANNING,
        at="2026-08-01T12:30:00Z",
    )
    assert view.effective_influence is InfluenceLevel.RETRIEVAL_REFERENCE
    receipt = build_sharing_receipt(view=view, issued_at="2026-08-01T12:30:01Z")
    assert verify_sharing_receipt(receipt)
    revoked = grant.model_copy(update={"revoked_at": "2026-08-01T12:20:00Z"})
    with pytest.raises(ValueError, match="expired or revoked"):
        delegate_memory(
            memory,
            revoked,
            purpose=PurposeCategory.SOFTWARE_CHANGE_PLANNING,
            at="2026-08-01T12:30:00Z",
        )


def test_consolidation_preserves_sources_authorities_conflicts_and_validity() -> None:
    first, second = _memory("1"), _memory("2")
    consolidation = consolidate_memories(
        (first, second), conflict_memory_ids=(second.object_id,)
    )
    assert consolidation.source_memory_ids == tuple(
        sorted((first.object_id, second.object_id))
    )
    assert consolidation.source_origin_ids == tuple(
        sorted((first.origin.origin_id, second.origin.origin_id))
    )
    assert consolidation.authority_labels == (AuthorityClass.REVIEWED_PROCEDURE.value,)
    assert consolidation.conflict_memory_ids == (second.object_id,)
    assert len(consolidation.validity_intervals) == 2
