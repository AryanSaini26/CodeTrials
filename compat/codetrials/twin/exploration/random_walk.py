"""Seeded bounded-random native exploration."""

from __future__ import annotations

from codetrials.twin.exploration.engine import (
    ExplicitStateSystem,
    ExplorationLimits,
    ExplorationResult,
    PropertyEvaluator,
    explore,
)


def random_walk(
    system: ExplicitStateSystem,
    evaluator: PropertyEvaluator,
    *,
    limits: ExplorationLimits | None = None,
) -> ExplorationResult:
    return explore(system, evaluator, strategy="random", limits=limits)
