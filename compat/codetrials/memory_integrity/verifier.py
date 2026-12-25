"""Offline verification dispatch for portable v5.1 memory artifacts."""

from __future__ import annotations

from codetrials.standard import StandardVerifierResult


def verify_memory_payload(payload: dict[str, object]) -> StandardVerifierResult:
    """Verify a supported signed memory artifact without network or private data."""

    artifact_type = str(payload.get("artifact_type", ""))
    try:
        ok = _verify(artifact_type, payload)
    except (KeyError, TypeError, ValueError):
        ok = False
    supported = artifact_type in _SUPPORTED
    return StandardVerifierResult(
        ok=ok,
        artifact_type=artifact_type or "unknown-memory-artifact",
        summary=(
            f"{artifact_type} VERIFIED" if ok else f"{artifact_type or 'memory artifact'} FAILED"
        ),
        details=(
            "source-free signed artifact checked offline",
            "private memory content is neither required nor accepted",
        )
        if supported
        else ("unsupported Memory Integrity artifact type",),
    )


def _verify(artifact_type: str, payload: dict[str, object]) -> bool:
    if artifact_type == "memory_object":
        from codetrials.memory_integrity.objects import MemoryObject, verify_memory_object

        return verify_memory_object(MemoryObject.model_validate(payload))
    if artifact_type == "memory_write_receipt":
        from codetrials.memory_integrity.writes import MemoryWriteReceipt, verify_write_receipt

        return verify_write_receipt(MemoryWriteReceipt.model_validate(payload))
    if artifact_type == "memory_provenance_bundle":
        from codetrials.memory_integrity.provenance import (
            MemoryProvenanceBundle,
            verify_provenance_bundle,
        )

        return verify_provenance_bundle(MemoryProvenanceBundle.model_validate(payload))
    if artifact_type == "memory_authority_transition":
        from codetrials.memory_integrity.authority import (
            AuthorityTransitionRecord,
            verify_authority_transition,
        )

        return verify_authority_transition(AuthorityTransitionRecord.model_validate(payload))
    if artifact_type == "memory_temporal_appraisal":
        from codetrials.memory_integrity.temporal import (
            TemporalAppraisalRecord,
            verify_temporal_appraisal,
        )

        return verify_temporal_appraisal(TemporalAppraisalRecord.model_validate(payload))
    if artifact_type == "memory_context_pack":
        from codetrials.memory_integrity.retrieval import ContextPack, verify_context_pack

        return verify_context_pack(ContextPack.model_validate(payload))
    if artifact_type == "memory_transaction_receipt":
        from codetrials.memory_integrity.transactions import (
            MemoryTransactionReceipt,
            verify_transaction_receipt,
        )

        return verify_transaction_receipt(MemoryTransactionReceipt.model_validate(payload))
    if artifact_type == "memory_sharing_receipt":
        from codetrials.memory_integrity.sharing import (
            MemorySharingReceipt,
            verify_sharing_receipt,
        )

        return verify_sharing_receipt(MemorySharingReceipt.model_validate(payload))
    if artifact_type == "memory_influence_receipt":
        from codetrials.memory_integrity.influence import (
            MemoryInfluenceReceipt,
            verify_influence_receipt,
        )

        return verify_influence_receipt(MemoryInfluenceReceipt.model_validate(payload))
    if artifact_type == "memory_repair_record":
        from codetrials.memory_integrity.repair import MemoryRepairRecord, verify_repair_record

        return verify_repair_record(MemoryRepairRecord.model_validate(payload))
    if artifact_type == "memory_deletion_record":
        from codetrials.memory_integrity.repair import MemoryDeletionRecord, verify_deletion_record

        return verify_deletion_record(MemoryDeletionRecord.model_validate(payload))
    return False


_SUPPORTED = frozenset(
    {
        "memory_object",
        "memory_write_receipt",
        "memory_provenance_bundle",
        "memory_authority_transition",
        "memory_temporal_appraisal",
        "memory_context_pack",
        "memory_transaction_receipt",
        "memory_sharing_receipt",
        "memory_influence_receipt",
        "memory_repair_record",
        "memory_deletion_record",
    }
)


def supported_artifact_types() -> tuple[str, ...]:
    return tuple(sorted(_SUPPORTED))
