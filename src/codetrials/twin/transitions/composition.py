"""Concurrent transition composition and independence analysis."""

from __future__ import annotations

from itertools import combinations

from pydantic import BaseModel, ConfigDict

from codetrials.twin.transitions.contracts import TransitionContract


class TransitionComposition(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    transition_ids: tuple[str, ...]
    independent_pairs: tuple[tuple[str, str], ...]
    conflicting_pairs: tuple[tuple[str, str], ...]
    failure_transition_ids: tuple[str, ...]
    environment_interference_ids: tuple[str, ...]


def transitions_conflict(left: TransitionContract, right: TransitionContract) -> bool:
    left_writes = set(left.resource_writes)
    right_writes = set(right.resource_writes)
    return bool(
        left_writes & (set(right.resource_reads) | right_writes)
        or right_writes & set(left.resource_reads)
    )


def compose_transitions(
    contracts: tuple[TransitionContract, ...],
    *,
    failure_transition_ids: tuple[str, ...] = (),
    environment_interference_ids: tuple[str, ...] = (),
) -> TransitionComposition:
    identifiers = [item.transition_id for item in contracts]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError("cannot compose duplicate transitions")
    independent: list[tuple[str, str]] = []
    conflicting: list[tuple[str, str]] = []
    for left, right in combinations(contracts, 2):
        first, second = sorted((left.transition_id, right.transition_id))
        pair = (first, second)
        (conflicting if transitions_conflict(left, right) else independent).append(pair)
    return TransitionComposition(
        transition_ids=tuple(sorted(identifiers)),
        independent_pairs=tuple(sorted(independent)),
        conflicting_pairs=tuple(sorted(conflicting)),
        failure_transition_ids=tuple(sorted(set(failure_transition_ids))),
        environment_interference_ids=tuple(sorted(set(environment_interference_ids))),
    )
