# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 8: cost analysis + budget check (under/over budget, unknown honest)."""

from __future__ import annotations

from codetrials.rollout.cost import (
    analyze_cost,
    check_budget,
    cost_from_dict,
    cost_report_html,
    explain_cost,
)
from codetrials.rollout.evidence import find_forbidden_keys
from tests.rollout_fixtures import org_evidence, scenario_evidence


def test_cost_is_labeled_estimate_and_public_safe() -> None:
    cost = analyze_cost(org_evidence())
    assert cost.is_estimate is True
    assert find_forbidden_keys(cost.to_dict()) == []
    assert cost_from_dict(cost.to_dict()).overall_cost_bucket == cost.overall_cost_bucket
    assert cost.cost_id in explain_cost(cost)
    assert "<table" in cost_report_html(cost)


def test_budget_under_and_over() -> None:
    cost = analyze_cost(scenario_evidence("high-cost-low-value"))
    over = check_budget(cost, monthly_limit_bucket="low")
    assert over.exceeded is True
    assert "BUDGET_THRESHOLD_EXCEEDED" in over.reason_codes
    under = check_budget(cost, monthly_limit_bucket="high")
    assert under.exceeded is False
