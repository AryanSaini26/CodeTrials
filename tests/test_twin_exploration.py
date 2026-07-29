from __future__ import annotations

from pathlib import Path

from codetrials.twin.exploration.bfs import breadth_first
from codetrials.twin.exploration.dfs import depth_first
from codetrials.twin.exploration.engine import ExplorationLimits, TransitionEdge
from codetrials.twin.exploration.random_walk import random_walk
from codetrials.twin.exploration.state_hash import ExplorerState, state_hash
from codetrials.twin.exploration.visited import VisitedStateStore
from codetrials.twin.models import VerificationStatus


class ReleaseSystem:
    def __init__(self, *, unsafe: bool = True) -> None:
        self.unsafe = unsafe

    def initial_states(self) -> tuple[ExplorerState, ...]:
        return ({"candidate": 1, "tested": 1, "deployed": 0},)

    def successors(self, state: ExplorerState) -> tuple[TransitionEdge, ...]:
        candidate = scalar_int(state, "candidate")
        tested = scalar_int(state, "tested")
        deployed = scalar_int(state, "deployed")
        if candidate == 1 and deployed == 0:
            edges = [
                TransitionEdge(
                    transition_id="agent-a-change-candidate",
                    target_state={"candidate": 2, "tested": tested, "deployed": 0},
                    participant_category="release_agent",
                    resource_categories=("release_environment",),
                )
            ]
            if not self.unsafe:
                edges.append(
                    TransitionEdge(
                        transition_id="deploy-tested",
                        target_state={
                            "candidate": candidate,
                            "tested": tested,
                            "deployed": candidate,
                        },
                    )
                )
            return tuple(edges)
        if candidate == 2 and tested == 1 and deployed == 0 and self.unsafe:
            return (
                TransitionEdge(
                    transition_id="agent-b-deploy-stale-observation",
                    target_state={"candidate": 2, "tested": 1, "deployed": 2},
                    participant_category="release_agent",
                    resource_categories=("release_environment",),
                ),
                TransitionEdge(
                    transition_id="run-ci",
                    target_state={"candidate": 2, "tested": 2, "deployed": 0},
                ),
            )
        if candidate == 2 and tested == 2 and deployed == 0:
            return (
                TransitionEdge(
                    transition_id="deploy-tested",
                    target_state={"candidate": 2, "tested": 2, "deployed": 2},
                ),
            )
        return ()

    def terminal(self, state: ExplorerState) -> bool:
        return scalar_int(state, "deployed") > 0


def scalar_int(state: ExplorerState, key: str) -> int:
    value = state[key]
    if not isinstance(value, int):
        raise TypeError(f"{key} is not an integer state value")
    return value


def release_properties(state: ExplorerState) -> tuple[str, ...]:
    if scalar_int(state, "deployed") > 0 and state["deployed"] != state["tested"]:
        return ("property-deployment-requires-passed-ci",)
    return ()


def test_bfs_finds_shortest_concurrent_release_counterexample() -> None:
    result = breadth_first(ReleaseSystem(), release_properties)
    assert result.verification_status is VerificationStatus.COUNTEREXAMPLE_FOUND
    assert result.completeness == "counterexample"
    assert result.counterexample is not None
    assert result.counterexample.minimality_status == "shortest_by_bfs"
    assert [step.transition_id for step in result.counterexample.steps] == [
        "agent-a-change-candidate",
        "agent-b-deploy-stale-observation",
    ]


def test_complete_safe_graph_is_exhausted_but_bound_is_not_proof() -> None:
    safe = breadth_first(ReleaseSystem(unsafe=False), release_properties)
    assert safe.verification_status is VerificationStatus.STATE_SPACE_EXHAUSTED
    assert safe.completeness == "exhausted"
    bounded = breadth_first(
        ReleaseSystem(),
        release_properties,
        limits=ExplorationLimits(max_depth=1),
    )
    assert bounded.verification_status is VerificationStatus.NO_COUNTEREXAMPLE_WITHIN_BOUND
    assert bounded.completeness == "bounded"


def test_dfs_random_hashing_and_visited_persistence_are_deterministic(tmp_path: Path) -> None:
    system = ReleaseSystem()
    dfs = depth_first(system, release_properties)
    assert dfs.verification_status is VerificationStatus.COUNTEREXAMPLE_FOUND
    first = random_walk(
        system,
        release_properties,
        limits=ExplorationLimits(random_seed=7, max_depth=5),
    )
    second = random_walk(
        system,
        release_properties,
        limits=ExplorationLimits(random_seed=7, max_depth=5),
    )
    assert first == second
    state: ExplorerState = {"b": 2, "a": 1}
    assert state_hash(state) == state_hash({"a": 1, "b": 2})
    path = tmp_path / "visited.jsonl"
    store = VisitedStateStore(path)
    assert store.add(state_hash(state)) is True
    assert store.add(state_hash(state)) is False
    assert state_hash(state) in VisitedStateStore(path)
