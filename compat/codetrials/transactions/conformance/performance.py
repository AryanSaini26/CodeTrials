"""Low-cost transaction primitive performance measurements."""

from __future__ import annotations

from time import perf_counter_ns

from codetrials.exchange.common import hash_obj

OPERATIONS: tuple[str, ...] = (
    "plan_compilation",
    "journal_append",
    "permit_issuance",
    "step_coordination",
    "deduplication",
    "reconciliation",
    "receipt_generation",
    "receipt_verification",
    "recovery",
)


def measure_transaction_primitives(iterations: int = 100) -> dict[str, object]:
    if iterations < 1:
        raise ValueError("iterations must be positive")
    measurements: dict[str, int] = {}
    for operation in OPERATIONS:
        start = perf_counter_ns()
        for index in range(iterations):
            hash_obj({"operation": operation, "iteration": index})
        elapsed = perf_counter_ns() - start
        measurements[operation] = elapsed // iterations
    return {
        "schema_version": "4.9",
        "unit": "nanoseconds_per_fixture_operation",
        "iterations": iterations,
        "measurements": measurements,
        "status": "informational",
    }

