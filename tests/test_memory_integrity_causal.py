from __future__ import annotations

import pytest

from codetrials.memory_integrity.causal import (
    CausalDependency,
    LamportClock,
    MetadataUpdate,
    MonotonicState,
    ReplicationCheckpoint,
    VectorRelation,
    VersionVector,
    build_causal_consistency_record,
    detect_concurrent_write,
    merge_non_authoritative_metadata,
    verify_causal_consistency_record,
)
from codetrials.memory_integrity.objects.types import AuthorityClass, MemoryType
from codetrials.memory_integrity.provenance import (
    MemoryEventLedger,
    MemoryEventType,
    append_event,
    verify_event_ledger,
)

HASH_A = "sha256:" + "a" * 64


def _dependency(event: str, writer: str, vector: VersionVector) -> CausalDependency:
    return CausalDependency(
        event_id=event,
        memory_id="mem-" + "1" * 24,
        writer_id=writer,
        lamport_clock=1,
        version_vector=vector,
    )


def test_lamport_clocks_and_event_causal_metadata_are_hash_bound() -> None:
    left = LamportClock(node_id="writer-a").tick()
    right = LamportClock(node_id="writer-b", counter=4)
    assert left.merge(right).counter == 5
    vector = VersionVector().increment("writer-a")
    ledger = append_event(
        MemoryEventLedger(),
        event_type=MemoryEventType.WRITE_ADMITTED,
        occurred_at="2026-08-01T12:00:00Z",
        memory_id="mem-" + "1" * 24,
        actor_origin_id="origin-" + "1" * 16,
        lamport_clock=left.counter,
        version_vector=vector.entries,
    )
    assert verify_event_ledger(ledger)
    assert ledger.events[0].version_vector == (("writer-a", 1),)


def test_version_vectors_detect_order_and_concurrency() -> None:
    first = VersionVector().increment("writer-a")
    second = first.increment("writer-a")
    concurrent = VersionVector().increment("writer-b")
    assert first.relation(second) is VectorRelation.BEFORE
    assert second.relation(first) is VectorRelation.AFTER
    assert first.relation(first) is VectorRelation.EQUAL
    assert first.relation(concurrent) is VectorRelation.CONCURRENT
    assert first.merge(concurrent).entries == (("writer-a", 1), ("writer-b", 1))


def test_safe_metadata_merge_and_authoritative_last_write_wins_refusal() -> None:
    left_vector = VersionVector().increment("writer-a")
    right_vector = VersionVector().increment("writer-b")
    left = _dependency("event-left", "writer-a", left_vector)
    right = _dependency("event-right", "writer-b", right_vector)
    conflict = detect_concurrent_write(
        memory_id=left.memory_id,
        left=left,
        right=right,
        memory_type=MemoryType.POLICY,
        authority=AuthorityClass.APPROVED_POLICY,
    )
    assert conflict is not None
    assert conflict.authoritative
    assert conflict.resolution == "explicit_resolution_required"
    merged = merge_non_authoritative_metadata(
        MetadataUpdate(
            memory_id=left.memory_id,
            writer_id="writer-a",
            version_vector=left_vector,
            limitations=("left",),
            labels=("reviewed",),
        ),
        MetadataUpdate(
            memory_id=left.memory_id,
            writer_id="writer-b",
            version_vector=right_vector,
            limitations=("right",),
            labels=("reviewed",),
        ),
    )
    assert merged.limitations == ("left", "right")
    assert merged.labels == ("reviewed",)


def test_monotonic_state_checkpoint_and_signed_consistency_record() -> None:
    state = MonotonicState(policy_revision=1).advance(policy_revision=2, revoked=True)
    with pytest.raises(ValueError, match="cannot be cleared"):
        state.advance(policy_revision=3, revoked=False)
    left = _dependency("event-left", "writer-a", VersionVector().increment("writer-a"))
    right = _dependency("event-right", "writer-b", VersionVector().increment("writer-b"))
    conflict = detect_concurrent_write(
        memory_id=left.memory_id,
        left=left,
        right=right,
        memory_type=MemoryType.AUTHORIZATION,
        authority=AuthorityClass.ACTION_ELIGIBLE_FACT,
    )
    assert conflict is not None
    checkpoint = ReplicationCheckpoint(
        checkpoint_id="checkpoint-fixture",
        replica_id="replica-fixture",
        version_vector=left.version_vector.merge(right.version_vector),
        ledger_head_hash=HASH_A,
        recorded_at="2026-08-01T12:05:00Z",
    )
    record = build_causal_consistency_record(
        dependencies=(left, right),
        conflicts=(conflict,),
        checkpoints=(checkpoint,),
        monotonic_state=state,
    )
    assert record.decision == "conflict"
    assert verify_causal_consistency_record(record)
    assert not verify_causal_consistency_record(
        record.model_copy(update={"signature": "fixture:bad"})
    )
