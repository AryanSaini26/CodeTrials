"""Observed transition, latency, and failure distributions."""

from __future__ import annotations

from collections import Counter

from pydantic import BaseModel, ConfigDict, Field

from codetrials.twin.conformance.projection import RuntimeTraceProjection


class TransitionCalibration(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    transition_id: str
    observed_count: int = Field(ge=0)
    observed_frequency: float = Field(ge=0.0, le=1.0)
    latency_distribution: dict[str, int]
    failure_distribution: dict[str, int]


class CalibrationReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    sample_count: int = Field(ge=0)
    transitions: tuple[TransitionCalibration, ...]
    claim: str = "observed_distribution_not_verified_probability"
    review_status: str = "review_required"
    limitations: tuple[str, ...] = (
        "observed frequencies do not establish future probabilities",
        "calibration cannot weaken approved properties automatically",
    )


def calibrate_observations(
    projections: tuple[RuntimeTraceProjection, ...],
) -> CalibrationReport:
    events = [event for projection in projections for event in projection.events]
    counts = Counter(event.transition_id for event in events)
    latency: dict[str, Counter[str]] = {}
    failures: dict[str, Counter[str]] = {}
    for event in events:
        latency.setdefault(event.transition_id, Counter())[event.duration_bucket] += 1
        if event.outcome_category not in {"success", "completed", "effect_confirmed"}:
            failures.setdefault(event.transition_id, Counter())[
                event.outcome_category
            ] += 1
    total = len(events)
    results = tuple(
        TransitionCalibration(
            transition_id=transition_id,
            observed_count=count,
            observed_frequency=count / total if total else 0.0,
            latency_distribution=dict(sorted(latency[transition_id].items())),
            failure_distribution=dict(
                sorted(failures.get(transition_id, Counter()).items())
            ),
        )
        for transition_id, count in sorted(counts.items())
    )
    return CalibrationReport(sample_count=total, transitions=results)
