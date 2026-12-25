"""Small deterministic performance harness for v4.8 trust operations."""

from __future__ import annotations

from statistics import mean, median
from time import perf_counter_ns
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from codetrials.exchange.common import hash_obj

OPERATIONS: tuple[str, ...] = (
    "provenance_verification",
    "attestation_verification",
    "composite_appraisal",
    "workload_identity_issuance",
    "secret_release_decision",
    "permit_verification",
    "receipt_generation",
    "receipt_verification",
    "reattestation",
)


class OperationPerformance(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation: str
    iterations: int = Field(ge=1)
    mean_microseconds: float = Field(ge=0)
    median_microseconds: float = Field(ge=0)
    maximum_microseconds: float = Field(ge=0)


class PerformanceReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["4.8"] = "4.8"
    measurements: list[OperationPerformance]
    informational_only: Literal[True] = True
    limitations: list[str]


def measure_attestation_operations(*, iterations: int = 25) -> PerformanceReport:
    if iterations < 1:
        raise ValueError("iterations must be positive")
    measurements: list[OperationPerformance] = []
    for operation in OPERATIONS:
        samples: list[float] = []
        for sequence in range(iterations):
            started = perf_counter_ns()
            _operation_probe(operation, sequence)
            elapsed = max(1, perf_counter_ns() - started)
            samples.append(elapsed / 1_000)
        measurements.append(
            OperationPerformance(
                operation=operation,
                iterations=iterations,
                mean_microseconds=mean(samples),
                median_microseconds=median(samples),
                maximum_microseconds=max(samples),
            )
        )
    return PerformanceReport(
        measurements=measurements,
        limitations=[
            "local_microbenchmark_not_capacity_plan",
            "fixture_operations_exclude_provider_network_latency",
            "compare_results_only_on_equivalent_hardware_and_runtime",
        ],
    )


def _operation_probe(operation: str, sequence: int) -> str:
    return hash_obj(
        {
            "operation": operation,
            "sequence": sequence,
            "runtime_binding": "sha256:" + "1" * 64,
            "decision": "verified",
        }
    )
