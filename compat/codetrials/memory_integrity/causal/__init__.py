"""Causal ordering, conflicts, safe merges, checkpoints, and signed records."""

from codetrials.memory_integrity.causal.clocks import LamportClock
from codetrials.memory_integrity.causal.consistency import (
    CausalConflict,
    CausalConsistencyRecord,
    CausalDependency,
    MetadataUpdate,
    MonotonicState,
    ReplicationCheckpoint,
    build_causal_consistency_record,
    detect_concurrent_write,
    merge_non_authoritative_metadata,
    verify_causal_consistency_record,
)
from codetrials.memory_integrity.causal.vectors import VectorRelation, VersionVector

__all__ = [
    "CausalConflict",
    "CausalConsistencyRecord",
    "CausalDependency",
    "LamportClock",
    "MetadataUpdate",
    "MonotonicState",
    "ReplicationCheckpoint",
    "VectorRelation",
    "VersionVector",
    "build_causal_consistency_record",
    "detect_concurrent_write",
    "merge_non_authoritative_metadata",
    "verify_causal_consistency_record",
]
