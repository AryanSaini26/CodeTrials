"""Explicit fault injection points for transaction lifecycle tests."""

from __future__ import annotations

from typing import Literal

FaultPoint = Literal[
    "before_request",
    "during_request",
    "after_effect_before_response",
    "after_response_before_journal",
    "during_prepare",
    "during_commit",
    "during_compensation",
    "during_approval",
    "during_lease_renewal",
    "during_reconciliation",
]


class ChaosFault(RuntimeError):
    def __init__(self, point: FaultPoint) -> None:
        super().__init__(f"fixture chaos fault at {point}")
        self.point = point


class ChaosInjector:
    def __init__(self, armed_points: set[FaultPoint] | None = None) -> None:
        self.armed_points = armed_points or set()
        self.triggered: list[FaultPoint] = []

    def inject(self, point: FaultPoint) -> None:
        if point in self.armed_points:
            self.triggered.append(point)
            raise ChaosFault(point)

