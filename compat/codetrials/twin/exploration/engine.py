"""Native breadth-first, depth-first, and bounded-random state exploration."""

from __future__ import annotations

import random
from collections import deque
from collections.abc import Callable
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

from codetrials.twin.exploration.state_hash import ExplorerState, state_hash
from codetrials.twin.exploration.visited import VisitedStateStore
from codetrials.twin.models import VerificationStatus


class TransitionEdge(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    transition_id: str
    target_state: ExplorerState
    participant_category: str = "modeled_participant"
    resource_categories: tuple[str, ...] = ()
    fault_category: str | None = None


class ExplicitStateSystem(Protocol):
    def initial_states(self) -> tuple[ExplorerState, ...]: ...

    def successors(self, state: ExplorerState) -> tuple[TransitionEdge, ...]: ...

    def terminal(self, state: ExplorerState) -> bool: ...


PropertyEvaluator = Callable[[ExplorerState], tuple[str, ...]]


def _transition_key(edge: TransitionEdge) -> str:
    return edge.transition_id


class ExplorationLimits(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    max_states: int = Field(default=100_000, ge=1)
    max_depth: int = Field(default=100, ge=0)
    starvation_bound: int = Field(default=20, ge=1)
    random_seed: int = 0


class TraceStep(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    sequence: int
    source_state_hash: str
    transition_id: str
    target_state_hash: str
    participant_category: str
    resource_categories: tuple[str, ...]
    fault_category: str | None = None


class NativeCounterexample(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    violated_property_id: str
    initial_state_hash: str
    final_state_hash: str
    steps: tuple[TraceStep, ...]
    minimality_status: Literal["shortest_by_bfs", "not_minimized"]
    limitations: tuple[str, ...]


class ExplorationResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    backend: Literal["native"] = "native"
    strategy: Literal["bfs", "dfs", "random"]
    verification_status: VerificationStatus
    completeness: Literal["exhausted", "bounded", "counterexample"]
    states_visited: int
    transitions_evaluated: int
    transition_coverage: tuple[str, ...]
    deadlock_state_hashes: tuple[str, ...]
    starvation_transition_ids: tuple[str, ...]
    max_depth_reached: int
    counterexample: NativeCounterexample | None
    bounds: dict[str, int]
    limitations: tuple[str, ...]


class _Node:
    __slots__ = ("depth", "enabled_history", "state", "steps")

    def __init__(
        self,
        state: ExplorerState,
        depth: int,
        steps: tuple[TraceStep, ...],
        enabled_history: dict[str, int] | None = None,
    ) -> None:
        self.state = state
        self.depth = depth
        self.steps = steps
        self.enabled_history = enabled_history or {}


def _counterexample(
    node: _Node,
    property_id: str,
    *,
    strategy: Literal["bfs", "dfs", "random"],
) -> NativeCounterexample:
    initial = node.steps[0].source_state_hash if node.steps else state_hash(node.state)
    return NativeCounterexample(
        violated_property_id=property_id,
        initial_state_hash=initial,
        final_state_hash=state_hash(node.state),
        steps=node.steps,
        minimality_status="shortest_by_bfs" if strategy == "bfs" else "not_minimized",
        limitations=("proof_applies_only_to_declared_finite_model",),
    )


def explore(
    system: ExplicitStateSystem,
    evaluate_properties: PropertyEvaluator,
    *,
    strategy: Literal["bfs", "dfs", "random"] = "bfs",
    limits: ExplorationLimits | None = None,
    visited_store: VisitedStateStore | None = None,
) -> ExplorationResult:
    configured = limits or ExplorationLimits()
    visited = visited_store or VisitedStateStore()
    initial = tuple(sorted(system.initial_states(), key=state_hash))
    if not initial:
        raise ValueError("explicit-state system requires at least one initial state")
    frontier: deque[_Node] = deque(_Node(state, 0, ()) for state in initial)
    rng = random.Random(configured.random_seed)
    transitions_evaluated = 0
    coverage: set[str] = set()
    deadlocks: set[str] = set()
    starvation: set[str] = set()
    max_depth_reached = 0
    bounded = False

    while frontier:
        node = frontier.popleft() if strategy == "bfs" else frontier.pop()
        current_hash = state_hash(node.state)
        if not visited.add(current_hash):
            continue
        max_depth_reached = max(max_depth_reached, node.depth)
        violations = evaluate_properties(node.state)
        if violations:
            counterexample = _counterexample(node, sorted(violations)[0], strategy=strategy)
            return ExplorationResult(
                strategy=strategy,
                verification_status=VerificationStatus.COUNTEREXAMPLE_FOUND,
                completeness="counterexample",
                states_visited=len(visited),
                transitions_evaluated=transitions_evaluated,
                transition_coverage=tuple(sorted(coverage)),
                deadlock_state_hashes=tuple(sorted(deadlocks)),
                starvation_transition_ids=tuple(sorted(starvation)),
                max_depth_reached=max_depth_reached,
                counterexample=counterexample,
                bounds={
                    "max_states": configured.max_states,
                    "max_depth": configured.max_depth,
                },
                limitations=("counterexample_is_model_specific",),
            )
        edges: tuple[TransitionEdge, ...] = tuple(
            sorted(system.successors(node.state), key=_transition_key)
        )
        if not edges and not system.terminal(node.state):
            deadlocks.add(current_hash)
        if node.depth >= configured.max_depth:
            if edges:
                bounded = True
            continue
        if len(visited) >= configured.max_states:
            bounded = True
            break
        enabled_ids = {edge.transition_id for edge in edges}
        next_history = {
            identifier: node.enabled_history.get(identifier, 0) + 1
            for identifier in enabled_ids
        }
        starvation.update(
            identifier
            for identifier, count in next_history.items()
            if count > configured.starvation_bound
        )
        transitions_evaluated += len(edges)
        coverage.update(enabled_ids)
        next_nodes: list[_Node] = []
        for edge in edges:
            target_hash = state_hash(edge.target_state)
            step = TraceStep(
                sequence=len(node.steps) + 1,
                source_state_hash=current_hash,
                transition_id=edge.transition_id,
                target_state_hash=target_hash,
                participant_category=edge.participant_category,
                resource_categories=edge.resource_categories,
                fault_category=edge.fault_category,
            )
            history = dict(next_history)
            history.pop(edge.transition_id, None)
            next_nodes.append(
                _Node(edge.target_state, node.depth + 1, (*node.steps, step), history)
            )
        if strategy == "random":
            rng.shuffle(next_nodes)
            if next_nodes:
                frontier.append(next_nodes[0])
                if len(next_nodes) > 1:
                    bounded = True
        else:
            frontier.extend(next_nodes)

    exhausted = not bounded and not frontier
    status = (
        VerificationStatus.STATE_SPACE_EXHAUSTED
        if exhausted
        else VerificationStatus.NO_COUNTEREXAMPLE_WITHIN_BOUND
    )
    return ExplorationResult(
        strategy=strategy,
        verification_status=status,
        completeness="exhausted" if exhausted else "bounded",
        states_visited=len(visited),
        transitions_evaluated=transitions_evaluated,
        transition_coverage=tuple(sorted(coverage)),
        deadlock_state_hashes=tuple(sorted(deadlocks)),
        starvation_transition_ids=tuple(sorted(starvation)),
        max_depth_reached=max_depth_reached,
        counterexample=None,
        bounds={
            "max_states": configured.max_states,
            "max_depth": configured.max_depth,
        },
        limitations=(
            ("complete_only_for_declared_finite_model",)
            if exhausted
            else ("no_counterexample_only_within_declared_bounds",)
        ),
    )
