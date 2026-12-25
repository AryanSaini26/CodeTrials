"""Reliability and recovery assertions over the required chaos catalog."""

from codetrials.transactions.chaos.scenarios import CHAOS_SCENARIOS


def recovery_conformance() -> dict[str, object]:
    unsafe_successes = [
        item.scenario_id
        for item in CHAOS_SCENARIOS
        if item.expected_state in {"success", "committed"}
        and not item.automatic_retry_allowed
    ]
    return {
        "schema_version": "4.9",
        "status": "passed" if not unsafe_successes else "failed",
        "scenario_count": len(CHAOS_SCENARIOS),
        "unsafe_successes": unsafe_successes,
        "durability_scope": "journal-backed decisions; participant effects remain per-contract",
    }

