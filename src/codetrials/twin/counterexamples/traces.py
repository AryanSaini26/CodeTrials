"""Normalize native explorer traces into Counterexample Record v1."""

from __future__ import annotations

from codetrials.twin.counterexamples.schema import (
    CounterexampleRecord,
    CounterexampleStep,
    MinimalityEvidence,
)
from codetrials.twin.exploration.engine import NativeCounterexample


def from_native_counterexample(
    counterexample: NativeCounterexample,
    *,
    assumptions: tuple[str, ...] = (),
    bound: int | None = None,
) -> CounterexampleRecord:
    steps = tuple(
        CounterexampleStep(
            sequence=step.sequence,
            source_state_hash=step.source_state_hash,
            transition_id=step.transition_id,
            target_state_hash=step.target_state_hash,
            participant_category=step.participant_category,
            resource_categories=step.resource_categories,
            fault_category=step.fault_category,
        )
        for step in counterexample.steps
    )
    return CounterexampleRecord(
        initial_state_hash=counterexample.initial_state_hash,
        final_state_hash=counterexample.final_state_hash,
        steps=steps,
        participant_categories=tuple(
            sorted({step.participant_category for step in steps})
        ),
        resource_state_categories=tuple(
            sorted({resource for step in steps for resource in step.resource_categories})
        ),
        violated_property_id=counterexample.violated_property_id,
        assumptions=tuple(sorted(set(assumptions))),
        bound=bound,
        backend="native",
        minimality=MinimalityEvidence(status=counterexample.minimality_status),
        limitations=tuple(sorted(set(counterexample.limitations))),
    )
