# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 12: execution plan and scheduler."""

from __future__ import annotations

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.routing import apply_routing, route_workgraph
from codetrials.workgraph.scheduler import (
    build_execution_plan,
    execution_plan_from_dict,
    scheduler_dry_run,
)
from tests.workgraph_fixtures import compiled


def test_levels_and_gates() -> None:
    _, graph = compiled("payment")
    routed = apply_routing(graph, route_workgraph(graph))
    plan = build_execution_plan(routed)
    assert plan.levels
    assert plan.human_gated_nodes
    assert find_forbidden_keys(plan.to_dict()) == []
    assert execution_plan_from_dict(plan.to_dict()).plan_id == plan.plan_id


def test_dry_run_identifies_parallel_and_sequential() -> None:
    _, graph = compiled("fullstack")
    dry = scheduler_dry_run(graph)
    assert "levels" in dry
    assert isinstance(dry["parallelizable_groups"], list)
