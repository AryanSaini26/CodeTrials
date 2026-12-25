"""Delegated-authority conservation and cycle detection."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class DelegatedAuthority(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    agent_category: str
    parent_agent_category: str = ""
    authority_categories: tuple[str, ...]


class AuthorityConservationResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    conserved: bool
    expanded_agent_categories: tuple[str, ...]
    circular_delegation_paths: tuple[tuple[str, ...], ...]
    reason_codes: tuple[str, ...]


def detect_circular_delegation(
    delegations: tuple[DelegatedAuthority, ...],
) -> tuple[tuple[str, ...], ...]:
    parents = {
        item.agent_category: item.parent_agent_category
        for item in delegations
        if item.parent_agent_category
    }
    cycles: set[tuple[str, ...]] = set()
    for start in sorted(parents):
        path: list[str] = []
        current = start
        while current in parents and current not in path:
            path.append(current)
            current = parents[current]
        if current in path:
            cycle = path[path.index(current) :]
            rotations = [
                tuple(cycle[index:] + cycle[:index]) for index in range(len(cycle))
            ]
            cycles.add(min(rotations))
    return tuple(sorted(cycles))


def check_authority_conservation(
    delegations: tuple[DelegatedAuthority, ...],
) -> AuthorityConservationResult:
    by_agent = {item.agent_category: item for item in delegations}
    expanded: list[str] = []
    for item in delegations:
        if not item.parent_agent_category:
            continue
        parent = by_agent.get(item.parent_agent_category)
        if parent is None or not set(item.authority_categories) <= set(
            parent.authority_categories
        ):
            expanded.append(item.agent_category)
    cycles = detect_circular_delegation(delegations)
    reasons: list[str] = []
    if expanded:
        reasons.append("TWIN_DELEGATED_AUTHORITY_EXPANDED")
    if cycles:
        reasons.append("TWIN_CIRCULAR_DELEGATION")
    return AuthorityConservationResult(
        conserved=not expanded and not cycles,
        expanded_agent_categories=tuple(sorted(expanded)),
        circular_delegation_paths=cycles,
        reason_codes=tuple(reasons) or ("TWIN_AUTHORITY_CONSERVED",),
    )
