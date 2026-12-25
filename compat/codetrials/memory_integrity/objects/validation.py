"""Structured Memory Object verification results."""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.memory_integrity.objects.schema import MemoryObject, verify_memory_object


@dataclass(frozen=True, slots=True)
class MemoryObjectVerification:
    status: str
    object_id: str
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": "5.1",
            "artifact_type": "memory_object_verification",
            "status": self.status,
            "object_id": self.object_id,
            "reason_codes": list(self.reason_codes),
        }


def validate_memory_object(memory: MemoryObject) -> MemoryObjectVerification:
    valid = verify_memory_object(memory)
    return MemoryObjectVerification(
        status="verified" if valid else "failed",
        object_id=memory.object_id,
        reason_codes=() if valid else ("MEMORY_SIGNATURE_INVALID",),
    )
