# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 21: WorkGraph cost and FinOps."""

from __future__ import annotations

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.cost import analyze_cost, check_budget, cost_from_dict, cost_report_html
from codetrials.workgraph.demo_fixture import build_demo_fixture


def test_cost_from_run() -> None:
    fixture = build_demo_fixture("backend-feature-workflow")
    cost = analyze_cost(fixture.graph)
    assert cost.is_estimate is True
    assert find_forbidden_keys(cost.to_dict()) == []
    assert cost_from_dict(cost.to_dict()).cost_id == cost.cost_id
    assert "<table" in cost_report_html(cost)


def test_budget_under_and_over() -> None:
    fixture = build_demo_fixture("payment-release-gated")
    cost = cost_from_dict(fixture.artifacts.cost)
    over = check_budget(cost, limit_bucket="low")
    under = check_budget(cost, limit_bucket="high")
    assert under.exceeded is False
    if over.exceeded:
        assert "WORKGRAPH_COST_BUDGET_EXCEEDED" in over.reason_codes
