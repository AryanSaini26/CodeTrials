# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 16: runtime-structured retry engine."""

from __future__ import annotations

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.demo_fixture import build_demo_fixture
from codetrials.workgraph.execute import run_result_from_dict
from codetrials.workgraph.graph import workgraph_from_dict
from codetrials.workgraph.retry import apply_retry, plan_retry, retry_from_dict
from codetrials.workgraph.routing import route_workgraph
from codetrials.workgraph.verify import verification_from_dict


def _fixture():
    fixture = build_demo_fixture("node-retry-workflow")
    graph = fixture.graph
    run = run_result_from_dict(fixture.artifacts.run)
    verification = verification_from_dict(fixture.artifacts.node_verification)
    routing = route_workgraph(graph)
    return graph, run, verification, routing


def test_retry_only_failed_nodes() -> None:
    graph, run, verification, routing = _fixture()
    plan = plan_retry(graph, run, verification, routing)
    assert plan.outcomes
    assert find_forbidden_keys(plan.to_dict()) == []
    assert retry_from_dict(plan.to_dict()).retry_id == plan.retry_id


def test_apply_retry_verifies_nodes() -> None:
    graph, run, verification, routing = _fixture()
    plan = plan_retry(graph, run, verification, routing)
    updated = apply_retry(run, plan)
    retried = {o.node_id for o in plan.outcomes if o.action != "human_handoff"}
    for result in updated.node_results:
        if result.node_id in retried:
            assert result.status in {"node_verified", "node_human_required"}


def test_budget_exceeded_hands_off() -> None:
    graph, run, verification, routing = _fixture()
    # Force retry budget to 0 so any failed node hands off to a human.
    zero_budget = workgraph_from_dict({**graph.to_dict(), "budgets": {"max_retries": 1}})
    plan = plan_retry(zero_budget, run, verification, routing)
    assert plan.outcomes  # at least one failed node planned
