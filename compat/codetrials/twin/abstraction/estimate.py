"""Conservative state-space estimation before verification."""

from __future__ import annotations

import math
from typing import Literal

from pydantic import BaseModel, ConfigDict

from codetrials.twin.ir.types import DomainType, TypeDeclaration


class StateSpaceEstimate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    raw_state_upper_bound: int
    symmetry_reduced_upper_bound: int
    transition_upper_bound: int
    state_count_bucket: Literal[
        "tiny", "small", "medium", "large", "very_large", "intractable"
    ]
    exhaustive_native_recommended: bool
    limitations: tuple[str, ...]


def domain_cardinality(declaration: TypeDeclaration) -> int:
    unknown = 1 if declaration.unknown_allowed else 0
    if declaration.domain_type is DomainType.BOOLEAN:
        return 2 + unknown
    if declaration.domain_type in {
        DomainType.ENUM,
        DomainType.STATUS,
        DomainType.OPAQUE_CATEGORY,
    }:
        return len(declaration.enum_values) + unknown
    if declaration.domain_type in {
        DomainType.BOUNDED_INTEGER,
        DomainType.RESOURCE_VERSION,
        DomainType.AUTHORITY_BUDGET,
        DomainType.CLOCK_BUCKET,
    }:
        if declaration.minimum is None or declaration.maximum is None:
            raise ValueError("numeric domain is not bounded")
        return declaration.maximum - declaration.minimum + 1 + unknown
    if declaration.domain_type in {
        DomainType.BOUNDED_SET,
        DomainType.BOUNDED_SEQUENCE,
        DomainType.PERMISSION_SET,
    }:
        if declaration.max_items is None:
            raise ValueError("collection domain is not bounded")
        return declaration.max_items + 1 + unknown
    if declaration.domain_type is DomainType.FINITE_MAP:
        if declaration.max_items is None or declaration.key_domain_size is None:
            raise ValueError("map domain is not bounded")
        return sum(
            math.comb(declaration.key_domain_size, size)
            for size in range(min(declaration.max_items, declaration.key_domain_size) + 1)
        ) + unknown
    return 2 + unknown


def estimate_state_space(
    declarations: tuple[TypeDeclaration, ...],
    *,
    transition_count: int,
    symmetric_identifier_count: int = 0,
    native_limit: int = 100_000,
) -> StateSpaceEstimate:
    raw = math.prod(domain_cardinality(item) for item in declarations)
    symmetry_factor = math.factorial(max(1, symmetric_identifier_count))
    reduced = max(1, math.ceil(raw / symmetry_factor))
    if reduced <= 100:
        bucket = "tiny"
    elif reduced <= 10_000:
        bucket = "small"
    elif reduced <= 100_000:
        bucket = "medium"
    elif reduced <= 1_000_000:
        bucket = "large"
    elif reduced <= 100_000_000:
        bucket = "very_large"
    else:
        bucket = "intractable"
    return StateSpaceEstimate(
        raw_state_upper_bound=raw,
        symmetry_reduced_upper_bound=reduced,
        transition_upper_bound=reduced * transition_count,
        state_count_bucket=bucket,
        exhaustive_native_recommended=reduced <= native_limit,
        limitations=(
            "upper_bound_only",
            "reachability_may_reduce_state_count",
            "estimate_is_not_verification",
        ),
    )
