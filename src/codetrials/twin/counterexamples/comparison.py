"""Counterexample comparison projections."""

from __future__ import annotations

from codetrials.twin.counterexamples.schema import (
    CounterexampleComparison,
    CounterexampleRecord,
)


def compare_counterexamples(
    left: CounterexampleRecord,
    right: CounterexampleRecord,
) -> CounterexampleComparison:
    left_ids = {step.transition_id for step in left.steps}
    right_ids = {step.transition_id for step in right.steps}
    shared = left_ids & right_ids
    denominator = len(left_ids | right_ids)
    return CounterexampleComparison(
        same_violation=left.violated_property_id == right.violated_property_id,
        shared_transition_ids=tuple(sorted(shared)),
        only_left_transition_ids=tuple(sorted(left_ids - right_ids)),
        only_right_transition_ids=tuple(sorted(right_ids - left_ids)),
        shared_participant_categories=tuple(
            sorted(set(left.participant_categories) & set(right.participant_categories))
        ),
        left_step_count=len(left.steps),
        right_step_count=len(right.steps),
        causal_overlap_ratio=(len(shared) / denominator if denominator else 1.0),
    )
