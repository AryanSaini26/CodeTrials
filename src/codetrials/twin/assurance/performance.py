"""Informational performance measurements for required Twin operations."""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping

from pydantic import BaseModel, ConfigDict, Field

PERFORMANCE_OPERATIONS: tuple[str, ...] = (
    "model_compilation",
    "state_space_estimation",
    "states_per_second",
    "transition_evaluation",
    "counterexample_minimization",
    "backend_startup",
    "envelope_generation",
    "trace_conformance",
)


class PerformanceMeasurement(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    operation: str
    iterations: int = Field(ge=1)
    mean_microseconds: float = Field(gt=0)
    observed_rate_per_second: float = Field(gt=0)


class PerformanceReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    measurements: tuple[PerformanceMeasurement, ...]
    informational_only: bool = True
    environment_category: str = "local_fixture"


def measure_twin_operations(
    operations: Mapping[str, Callable[[], object]],
    *,
    iterations: int = 3,
) -> PerformanceReport:
    missing = set(PERFORMANCE_OPERATIONS) - set(operations)
    if missing:
        raise ValueError(
            "missing performance operations: " + ", ".join(sorted(missing))
        )
    results: list[PerformanceMeasurement] = []
    for operation in PERFORMANCE_OPERATIONS:
        started = time.perf_counter_ns()
        for _ in range(iterations):
            operations[operation]()
        elapsed_ns = max(time.perf_counter_ns() - started, 1)
        mean_us = elapsed_ns / iterations / 1_000
        results.append(
            PerformanceMeasurement(
                operation=operation,
                iterations=iterations,
                mean_microseconds=mean_us,
                observed_rate_per_second=iterations / (elapsed_ns / 1_000_000_000),
            )
        )
    return PerformanceReport(measurements=tuple(results))
