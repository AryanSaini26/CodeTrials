"""Replay-safe counterexample minimization."""

from __future__ import annotations

from collections.abc import Callable

from codetrials.twin.counterexamples.schema import (
    CounterexampleRecord,
    CounterexampleStep,
    MinimalityEvidence,
)

ViolationReplay = Callable[[tuple[CounterexampleStep, ...], tuple[str, ...]], bool]


def _renumber(steps: tuple[CounterexampleStep, ...]) -> tuple[CounterexampleStep, ...]:
    return tuple(
        step.model_copy(update={"sequence": sequence})
        for sequence, step in enumerate(steps, start=1)
    )


def minimize_counterexample(
    record: CounterexampleRecord,
    replay_preserves_violation: ViolationReplay | None = None,
) -> CounterexampleRecord:
    """Minimize a record without ever assuming that a removed step is irrelevant."""

    steps = record.steps
    assumptions = tuple(sorted(set(record.assumptions)))
    original_steps = len(steps)
    original_participants = len(record.participant_categories)
    original_faults = sum(step.fault_category is not None for step in steps)
    original_changes = sum(len(step.resource_state_changes) for step in steps)
    original_assumptions = len(record.assumptions)

    if replay_preserves_violation is not None:
        changed = True
        while changed:
            changed = False
            for index in range(len(steps)):
                candidate = steps[:index] + steps[index + 1 :]
                if replay_preserves_violation(candidate, assumptions):
                    steps = candidate
                    changed = True
                    break
        for assumption in assumptions:
            candidate_assumptions = tuple(
                item for item in assumptions if item != assumption
            )
            if replay_preserves_violation(steps, candidate_assumptions):
                assumptions = candidate_assumptions

    steps = _renumber(steps)
    participants = tuple(sorted({step.participant_category for step in steps}))
    resources = tuple(
        sorted({
            resource
            for step in steps
            for resource in (*step.resource_categories, *step.resource_state_changes)
        })
    )
    faults = sum(step.fault_category is not None for step in steps)
    changes = sum(len(step.resource_state_changes) for step in steps)
    status = (
        "locally_minimal_by_replay"
        if replay_preserves_violation is not None
        else (
            "shortest_by_bfs"
            if record.minimality.status == "shortest_by_bfs"
            else "metadata_normalized"
        )
    )
    return record.model_copy(
        update={
            "steps": steps,
            "participant_categories": participants,
            "resource_state_categories": resources,
            "assumptions": assumptions,
            "minimality": MinimalityEvidence(
                status=status,
                replay_validated=replay_preserves_violation is not None,
                removed_steps=original_steps - len(steps),
                removed_participants=original_participants - len(participants),
                removed_faults=original_faults - faults,
                removed_resource_changes=original_changes - changes,
                removed_assumptions=original_assumptions - len(assumptions),
            ),
        }
    )
