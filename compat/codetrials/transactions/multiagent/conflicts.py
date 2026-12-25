"""Static multi-agent conflict detection."""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.transactions.multiagent.delegation import TransactionDelegationRecord
from codetrials.transactions.multiagent.subtransactions import SubTransaction


@dataclass(frozen=True, slots=True)
class MultiAgentConflict:
    category: str
    member_ids: tuple[str, ...]


def detect_conflicts(
    delegations: list[TransactionDelegationRecord],
    subtransactions: list[SubTransaction],
) -> list[MultiAgentConflict]:
    conflicts: list[MultiAgentConflict] = []
    seen_subs: set[str] = set()
    for delegation in delegations:
        if delegation.sub_transaction_id in seen_subs:
            conflicts.append(
                MultiAgentConflict(
                    "duplicate_sub_transaction", (delegation.sub_transaction_id,)
                )
            )
        seen_subs.add(delegation.sub_transaction_id)
    for index, left in enumerate(subtransactions):
        for right in subtransactions[index + 1 :]:
            if set(left.resource_hashes) & set(right.resource_hashes):
                conflicts.append(
                    MultiAgentConflict(
                        "same_resource_mutation",
                        (left.sub_transaction_id, right.sub_transaction_id),
                    )
                )
            if (
                left.expected_final_state
                and right.expected_final_state
                and left.expected_final_state != right.expected_final_state
                and set(left.resource_hashes) & set(right.resource_hashes)
            ):
                conflicts.append(
                    MultiAgentConflict(
                        "incompatible_final_states",
                        (left.sub_transaction_id, right.sub_transaction_id),
                    )
                )
    conflicts.extend(_delegation_cycles(subtransactions))
    return conflicts


def _delegation_cycles(
    subtransactions: list[SubTransaction],
) -> list[MultiAgentConflict]:
    graph = {
        item.sub_transaction_id: set(item.dependency_ids) for item in subtransactions
    }
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str) -> tuple[str, ...] | None:
        if node in visiting:
            return (node,)
        if node in visited:
            return None
        visiting.add(node)
        for target in graph.get(node, set()):
            cycle = visit(target)
            if cycle:
                return (node, *cycle)
        visiting.remove(node)
        visited.add(node)
        return None

    for node in sorted(graph):
        cycle = visit(node)
        if cycle:
            return [MultiAgentConflict("circular_delegation", cycle)]
    return []

