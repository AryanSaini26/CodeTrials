"""Deterministic abstraction and state-space reduction primitives."""

from __future__ import annotations

from itertools import pairwise
from math import ceil
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from codetrials.twin.state.variables import ScalarValue, StateValue
from codetrials.twin.transitions.composition import transitions_conflict
from codetrials.twin.transitions.contracts import TransitionContract


class AbstractionBucket(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    category: str
    minimum: int
    maximum: int


class AbstractionDomain(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    domain_id: str
    source_type: Literal["bounded_integer", "bounded_collection", "identifier", "participant"]
    buckets: tuple[AbstractionBucket, ...] = ()
    max_items: int | None = Field(default=None, ge=0)
    symmetry_enabled: bool = False

    @model_validator(mode="after")
    def coherent(self) -> AbstractionDomain:
        if self.source_type == "bounded_integer" and not self.buckets:
            raise ValueError("integer abstraction requires buckets")
        ordered = sorted(self.buckets, key=lambda item: item.minimum)
        for before, after in pairwise(ordered):
            if before.maximum >= after.minimum:
                raise ValueError("abstraction buckets overlap")
        if self.source_type == "bounded_collection" and self.max_items is None:
            raise ValueError("collection abstraction requires max_items")
        return self

    def abstract(self, value: int | tuple[ScalarValue, ...] | str) -> str | int:
        if isinstance(value, int):
            for bucket in self.buckets:
                if bucket.minimum <= value <= bucket.maximum:
                    return bucket.category
            raise ValueError("value lies outside abstraction buckets")
        if isinstance(value, tuple):
            if self.max_items is None:
                raise ValueError("collection abstraction has no bound")
            return min(len(value), self.max_items)
        return value


def bounded_integer_domain(
    domain_id: str,
    *,
    minimum: int,
    maximum: int,
    bucket_count: int,
) -> AbstractionDomain:
    if minimum > maximum or bucket_count < 1:
        raise ValueError("invalid integer abstraction bound")
    width = ceil((maximum - minimum + 1) / bucket_count)
    buckets = tuple(
        AbstractionBucket(
            category=f"bucket_{index}",
            minimum=start,
            maximum=min(maximum, start + width - 1),
        )
        for index, start in enumerate(range(minimum, maximum + 1, width))
    )
    return AbstractionDomain(
        domain_id=domain_id,
        source_type="bounded_integer",
        buckets=buckets,
    )


def canonicalize_identifiers(values: tuple[str, ...], *, prefix: str) -> dict[str, str]:
    return {
        value: f"{prefix}_{index}"
        for index, value in enumerate(sorted(set(values)))
    }


def partial_order_ample_set(
    enabled: tuple[TransitionContract, ...],
) -> tuple[TransitionContract, ...]:
    if len(enabled) < 2:
        return enabled
    pivot = min(enabled, key=lambda item: item.transition_id)
    selected = [pivot]
    selected.extend(
        item
        for item in enabled
        if item.transition_id != pivot.transition_id and transitions_conflict(pivot, item)
    )
    return tuple(sorted(selected, key=lambda item: item.transition_id))


def project_state(
    state: dict[str, StateValue],
    *,
    variable_ids: tuple[str, ...],
) -> dict[str, StateValue]:
    missing = set(variable_ids) - set(state)
    if missing:
        raise ValueError(f"state projection references unknown variables: {sorted(missing)}")
    return {name: state[name] for name in sorted(set(variable_ids))}
