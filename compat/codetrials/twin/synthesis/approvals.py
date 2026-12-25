"""Approval-boundary synthesis."""

from __future__ import annotations

from codetrials.twin.counterexamples.schema import CounterexampleRecord
from codetrials.twin.synthesis.guards import (
    GuardKind,
    GuardSuggestion,
    build_guard_suggestion,
)


def synthesize_approval_boundaries(
    record: CounterexampleRecord,
) -> tuple[GuardSuggestion, ...]:
    candidates: list[GuardSuggestion] = []
    for step in record.steps:
        identifier = step.transition_id.lower()
        if any(
            token in identifier
            for token in ("deploy", "delete", "publish", "release", "commit")
        ):
            candidates.append(
                build_guard_suggestion(
                    record,
                    GuardKind.ADD_APPROVAL_BOUNDARY,
                    "Place a reviewed approval boundary before an irreversible category.",
                    (step.transition_id,),
                )
            )
    return tuple(candidates)
