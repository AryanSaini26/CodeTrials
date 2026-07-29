"""Abstraction fidelity and limitation reporting."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

FidelityStatus = Literal[
    "calibrated",
    "calibrated_with_limitations",
    "partially_calibrated",
    "stale",
    "divergent",
    "insufficient_observation",
    "fixture_only",
    "synthetic_only",
    "unknown",
]


class FidelityReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: FidelityStatus
    exact_variable_count: int
    abstracted_variable_count: int
    symmetry_reduction_enabled: bool
    partial_order_reduction_enabled: bool
    known_precision_losses: tuple[str, ...]
    soundness_limitations: tuple[str, ...]


def report_fidelity(
    *,
    origin: Literal["fixture", "synthetic", "modeled", "observed"],
    exact_variables: int,
    abstracted_variables: int,
    precision_losses: tuple[str, ...] = (),
    soundness_limitations: tuple[str, ...] = (),
    symmetry: bool = False,
    partial_order: bool = False,
) -> FidelityReport:
    if origin == "fixture":
        status: FidelityStatus = "fixture_only"
    elif origin == "synthetic":
        status = "synthetic_only"
    elif soundness_limitations:
        status = "partially_calibrated"
    elif precision_losses:
        status = "calibrated_with_limitations"
    else:
        status = "calibrated"
    return FidelityReport(
        status=status,
        exact_variable_count=exact_variables,
        abstracted_variable_count=abstracted_variables,
        symmetry_reduction_enabled=symmetry,
        partial_order_reduction_enabled=partial_order,
        known_precision_losses=tuple(sorted(set(precision_losses))),
        soundness_limitations=tuple(sorted(set(soundness_limitations))),
    )
