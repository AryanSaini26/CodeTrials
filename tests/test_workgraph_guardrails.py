# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 11: guardrail and approval planner."""

from __future__ import annotations

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.guardrails import (
    approval_plan_from_dict,
    guardrail_plan_from_dict,
    plan_approvals,
    plan_guardrails,
)
from tests.workgraph_fixtures import compiled


def test_guardrail_plan_maps_subsystems() -> None:
    _, graph = compiled("payment")
    plan = plan_guardrails(graph)
    assert plan.node_guardrails
    assert plan.subsystems
    assert find_forbidden_keys(plan.to_dict()) == []
    assert guardrail_plan_from_dict(plan.to_dict()).plan_id == plan.plan_id


def test_sensitive_requires_approval_and_release() -> None:
    _, graph = compiled("payment")
    plan = plan_approvals(graph)
    assert plan.approvals
    assert plan.release_assurance_required
    assert approval_plan_from_dict(plan.to_dict()).plan_id == plan.plan_id


def test_standard_graph_minimal_approvals() -> None:
    _, graph = compiled("docs")
    plan = plan_approvals(graph)
    assert plan.budget_approval_required is False
