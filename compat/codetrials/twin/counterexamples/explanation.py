"""Deterministic source-free causal explanation."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.twin.counterexamples.schema import CounterexampleRecord


class CausalExplanation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    violated_property_id: str
    trigger_transition_id: str
    enabling_transition_ids: tuple[str, ...]
    participant_categories: tuple[str, ...]
    fault_categories: tuple[str, ...]
    resource_categories: tuple[str, ...]
    narrative: str
    limitations: tuple[str, ...]


def explain_counterexample(record: CounterexampleRecord) -> CausalExplanation:
    trigger = record.steps[-1].transition_id if record.steps else "initial_state"
    enabling = tuple(step.transition_id for step in record.steps[:-1])
    faults = tuple(
        sorted({
            step.fault_category
            for step in record.steps
            if step.fault_category is not None
        })
    )
    narrative = (
        f"Property {record.violated_property_id} is violated after transition category "
        f"{trigger}; {len(enabling)} preceding modeled transition(s) establish the "
        "source-free causal prefix."
    )
    return CausalExplanation(
        violated_property_id=record.violated_property_id,
        trigger_transition_id=trigger,
        enabling_transition_ids=enabling,
        participant_categories=record.participant_categories,
        fault_categories=faults,
        resource_categories=record.resource_state_categories,
        narrative=narrative,
        limitations=(
            "causal explanation is model-relative",
            "categories do not identify source code or production data",
        ),
    )
