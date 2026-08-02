"""Authority-narrowed grants, multi-agent consolidation, and sharing receipts."""

from codetrials.memory_integrity.sharing.models import (
    ConsolidatedMemory,
    MemorySharingReceipt,
    SharedMemoryGrant,
    SharedMemoryView,
    build_sharing_receipt,
    consolidate_memories,
    delegate_memory,
    verify_sharing_receipt,
)

__all__ = [
    "ConsolidatedMemory",
    "MemorySharingReceipt",
    "SharedMemoryGrant",
    "SharedMemoryView",
    "build_sharing_receipt",
    "consolidate_memories",
    "delegate_memory",
    "verify_sharing_receipt",
]
