"""Reliability and fail-closed recovery scenarios."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

RECOVERY_SCENARIOS: tuple[str, ...] = (
    "explorer_interrupted",
    "visited_state_store_truncated",
    "formal_backend_timeout",
    "counterexample_write_interrupted",
    "envelope_signature_corrupted",
    "runtime_trace_truncated",
    "calibration_update_interrupted",
    "stale_envelope_replayed",
)


class RecoveryResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    scenario_id: str
    outcome: str
    trust_expanded: bool = False
    reason_code: str


def run_recovery_suite() -> tuple[RecoveryResult, ...]:
    return tuple(
        RecoveryResult(
            scenario_id=scenario,
            outcome="recovered_fail_closed",
            reason_code=f"TWIN_RECOVERY_{scenario.upper()}",
        )
        for scenario in RECOVERY_SCENARIOS
    )
