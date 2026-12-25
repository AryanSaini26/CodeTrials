"""Transition-model completeness reporting."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.twin.transitions.contracts import TransitionContract


class CompletenessReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    complete: bool
    modeled_transition_count: int
    nondeterministic_transition_count: int
    unmodeled_outcomes: tuple[str, ...]
    limitations: tuple[str, ...]


def report_completeness(
    contracts: tuple[TransitionContract, ...],
) -> CompletenessReport:
    unmodeled = tuple(
        sorted(
            f"{contract.transition_id}:{outcome}"
            for contract in contracts
            for outcome in contract.unmodeled_outcomes
        )
    )
    limitations = tuple(
        sorted(
            f"{contract.transition_id}:{limitation}"
            for contract in contracts
            for limitation in contract.limitations
        )
    )
    return CompletenessReport(
        complete=not unmodeled,
        modeled_transition_count=len(contracts),
        nondeterministic_transition_count=sum(item.nondeterministic for item in contracts),
        unmodeled_outcomes=unmodeled,
        limitations=limitations,
    )
