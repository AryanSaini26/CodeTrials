"""Nested sub-transaction compensation ordering."""

from __future__ import annotations

from codetrials.transactions.multiagent.subtransactions import SubTransaction


def nested_compensation_order(
    subtransactions: list[SubTransaction], committed_ids: set[str]
) -> list[str]:
    """Return committed children before their dependencies, deterministically."""
    by_id = {item.sub_transaction_id: item for item in subtransactions}
    ordered: list[str] = []
    visited: set[str] = set()

    def visit(item_id: str) -> None:
        if item_id in visited or item_id not in committed_ids:
            return
        visited.add(item_id)
        ordered.append(item_id)
        for dependency in sorted(by_id[item_id].dependency_ids):
            visit(dependency)

    dependents_first = sorted(
        committed_ids,
        key=lambda item_id: len(by_id[item_id].dependency_ids),
        reverse=True,
    )
    for item_id in dependents_first:
        visit(item_id)
    return ordered

