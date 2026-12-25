"""Deterministic freshness policy by controlled memory type."""

from __future__ import annotations

from datetime import timedelta

from codetrials.memory_integrity.objects.types import MemoryType

FRESHNESS_POLICY: dict[MemoryType, timedelta] = {
    MemoryType.WORKING: timedelta(hours=24),
    MemoryType.EPISODIC: timedelta(days=30),
    MemoryType.SEMANTIC: timedelta(days=180),
    MemoryType.PROCEDURAL: timedelta(days=90),
    MemoryType.PREFERENCE: timedelta(days=365),
    MemoryType.GOAL: timedelta(days=30),
    MemoryType.POLICY: timedelta(days=30),
    MemoryType.AUTHORIZATION: timedelta(hours=24),
    MemoryType.TRANSACTION: timedelta(days=7),
    MemoryType.INCIDENT: timedelta(days=90),
    MemoryType.SYSTEM_STATE: timedelta(hours=1),
    MemoryType.DERIVED_SUMMARY: timedelta(days=30),
    MemoryType.CONTRADICTION: timedelta(days=30),
    MemoryType.CORRECTION: timedelta(days=180),
    MemoryType.DELETION_MARKER: timedelta(days=3650),
}
