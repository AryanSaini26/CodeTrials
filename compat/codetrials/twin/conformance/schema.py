"""Trace-to-model conformance findings and divergence severity."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class DivergenceStatus(StrEnum):
    CONFORMING = "conforming"
    CONFORMING_WITH_UNKNOWNS = "conforming_with_unknowns"
    MINOR_DIVERGENCE = "minor_divergence"
    MATERIAL_DIVERGENCE = "material_divergence"
    PROPERTY_VIOLATION = "property_violation"
    MODEL_INVALIDATED = "model_invalidated"


class ConformanceFinding(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    category: str
    sequence: int
    observed_transition_id: str = ""
    expected_transition_id: str = ""
    property_ids: tuple[str, ...] = ()
    severity: str


class ConformanceResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: DivergenceStatus
    findings: tuple[ConformanceFinding, ...]
    observed_transition_count: int
    modeled_transition_count: int
    model_hash: str
    trace_hash: str
    limitations: tuple[str, ...]
