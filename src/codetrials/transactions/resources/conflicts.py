"""Concurrent reservation and wait-graph conflict detection."""

from __future__ import annotations

from codetrials.transactions.resources.reservations import Reservation


def reservation_conflicts(reservations: tuple[Reservation, ...]) -> tuple[tuple[str, str], ...]:
    conflicts: list[tuple[str, str]] = []
    active = [item for item in reservations if item.state == "active"]
    for index, left in enumerate(active):
        for right in active[index + 1:]:
            if (
                left.resource_hash == right.resource_hash
                and left.transaction_id != right.transaction_id
            ):
                first, second = sorted((left.reservation_id, right.reservation_id))
                conflicts.append((first, second))
    return tuple(sorted(set(conflicts)))


def detect_deadlock(wait_for: dict[str, set[str]]) -> tuple[str, ...]:
    visiting: set[str] = set()
    visited: set[str] = set()
    cycle: list[str] = []

    def visit(node: str) -> bool:
        visiting.add(node)
        for dependency in sorted(wait_for.get(node, set())):
            if dependency in visiting:
                cycle.extend((dependency, node))
                return True
            if dependency not in visited and visit(dependency):
                return True
        visiting.remove(node)
        visited.add(node)
        return False

    for node in sorted(wait_for):
        if node not in visited and visit(node):
            break
    return tuple(sorted(set(cycle)))
