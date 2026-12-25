"""Breadth-first native exploration."""

from __future__ import annotations

from codetrials.twin.exploration.engine import (
    ExplicitStateSystem,
    ExplorationLimits,
    ExplorationResult,
    PropertyEvaluator,
    explore,
)


def breadth_first(
    system: ExplicitStateSystem,
    evaluator: PropertyEvaluator,
    *,
    limits: ExplorationLimits | None = None,
) -> ExplorationResult:
    return explore(system, evaluator, strategy="bfs", limits=limits)
