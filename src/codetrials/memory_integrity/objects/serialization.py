"""Deterministic Memory Object v1 serialization."""

from __future__ import annotations

from codetrials.exchange.common import canonical
from codetrials.memory_integrity.objects.schema import MemoryObject


def serialize_memory_object(memory: MemoryObject) -> str:
    return canonical(memory.model_dump(mode="json"))


def parse_memory_object(serialized: str) -> MemoryObject:
    return MemoryObject.model_validate_json(serialized)
