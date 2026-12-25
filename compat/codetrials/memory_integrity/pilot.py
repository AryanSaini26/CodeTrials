"""Deterministic fixture appliance for the v5.1 protected-memory pilot."""

from __future__ import annotations

PILOT_COMPONENTS: tuple[str, ...] = (
    "Agent fixture",
    "Memory Gateway",
    "memory backend",
    "Write Guard",
    "Retrieval Guard",
    "Context assembler",
    "Transaction coordinator",
    "Twin gate",
    "Signal receiver",
    "Repair worker",
    "Standalone verifier",
)


def memory_pilot_appliance() -> dict[str, object]:
    return {
        "schema_version": "5.1",
        "mode": "fixture",
        "components": list(PILOT_COMPONENTS),
        "scenario": "poisoned-memory-blocks-future-transaction",
        "decision": "blocked",
        "repair_status": "selective_repair_verified",
        "source_free": True,
        "production_writes": False,
        "limitations": ["deterministic appliance evidence is not a live customer deployment"],
    }
