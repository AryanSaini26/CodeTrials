"""Deterministic trace-to-model conformance checking."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj
from codetrials.twin.conformance.projection import RuntimeTraceProjection
from codetrials.twin.conformance.schema import (
    ConformanceFinding,
    ConformanceResult,
    DivergenceStatus,
)


class ModeledTransition(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    transition_id: str
    alternative_transition_ids: tuple[str, ...] = ()
    expected_source_state_hash: str = ""
    expected_target_state_hash: str = ""


class ModelTraceContract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    model_hash: str
    plan_hash: str
    transitions: tuple[ModeledTransition, ...]


def _finding(
    category: str,
    sequence: int,
    observed: str = "",
    expected: str = "",
    properties: tuple[str, ...] = (),
) -> ConformanceFinding:
    severity = {
        "valid_modeled_transition": "none",
        "valid_alternative_transition": "none",
        "unknown_observation": "unknown",
        "reordered_transition": "minor",
        "missing_transition": "material",
        "unmodeled_transition": "material",
        "state_mismatch": "material",
        "property_violation": "critical",
        "model_binding_mismatch": "critical",
    }[category]
    return ConformanceFinding(
        category=category,
        sequence=sequence,
        observed_transition_id=observed,
        expected_transition_id=expected,
        property_ids=properties,
        severity=severity,
    )


def _status(findings: list[ConformanceFinding]) -> DivergenceStatus:
    categories = {finding.category for finding in findings}
    if "model_binding_mismatch" in categories:
        return DivergenceStatus.MODEL_INVALIDATED
    if "property_violation" in categories:
        return DivergenceStatus.PROPERTY_VIOLATION
    if categories & {"unmodeled_transition", "missing_transition", "state_mismatch"}:
        return DivergenceStatus.MATERIAL_DIVERGENCE
    if "reordered_transition" in categories:
        return DivergenceStatus.MINOR_DIVERGENCE
    if "unknown_observation" in categories:
        return DivergenceStatus.CONFORMING_WITH_UNKNOWNS
    return DivergenceStatus.CONFORMING


def check_trace_conformance(
    projection: RuntimeTraceProjection,
    model: ModelTraceContract,
) -> ConformanceResult:
    findings: list[ConformanceFinding] = []
    if projection.plan_hash != model.plan_hash:
        findings.append(_finding("model_binding_mismatch", 0))
    expected_ids = [item.transition_id for item in model.transitions]
    consumed: set[int] = set()
    for index, observed in enumerate(projection.events):
        expected = model.transitions[index] if index < len(model.transitions) else None
        if observed.observation_status in {"unknown", "uncertain"}:
            findings.append(
                _finding(
                    "unknown_observation",
                    observed.sequence,
                    observed.transition_id,
                    expected.transition_id if expected else "",
                )
            )
        elif expected and observed.transition_id == expected.transition_id:
            consumed.add(index)
            findings.append(
                _finding(
                    "valid_modeled_transition",
                    observed.sequence,
                    observed.transition_id,
                    expected.transition_id,
                )
            )
        elif expected and observed.transition_id in expected.alternative_transition_ids:
            consumed.add(index)
            findings.append(
                _finding(
                    "valid_alternative_transition",
                    observed.sequence,
                    observed.transition_id,
                    expected.transition_id,
                )
            )
        elif observed.transition_id in expected_ids[index + 1 :]:
            consumed.add(expected_ids.index(observed.transition_id))
            findings.append(
                _finding(
                    "reordered_transition",
                    observed.sequence,
                    observed.transition_id,
                    expected.transition_id if expected else "",
                )
            )
        else:
            findings.append(
                _finding(
                    "unmodeled_transition",
                    observed.sequence,
                    observed.transition_id,
                    expected.transition_id if expected else "",
                )
            )
        if expected and (
            (
                expected.expected_source_state_hash
                and observed.source_state_hash != expected.expected_source_state_hash
            )
            or (
                expected.expected_target_state_hash
                and observed.target_state_hash != expected.expected_target_state_hash
            )
        ):
            findings.append(
                _finding(
                    "state_mismatch",
                    observed.sequence,
                    observed.transition_id,
                    expected.transition_id,
                )
            )
        if observed.property_violation_ids:
            findings.append(
                _finding(
                    "property_violation",
                    observed.sequence,
                    observed.transition_id,
                    properties=observed.property_violation_ids,
                )
            )
    for index, expected in enumerate(model.transitions):
        if index >= len(projection.events) and index not in consumed:
            findings.append(
                _finding(
                    "missing_transition",
                    index + 1,
                    expected=expected.transition_id,
                )
            )
    return ConformanceResult(
        status=_status(findings),
        findings=tuple(findings),
        observed_transition_count=len(projection.events),
        modeled_transition_count=len(model.transitions),
        model_hash=model.model_hash,
        trace_hash=hash_obj(projection.model_dump(mode="json")),
        limitations=(
            "conformance is limited to projected observations and the approved model",
            "unknown observations never grant authority",
        ),
    )
