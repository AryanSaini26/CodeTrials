# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 17: Agent FinOps policy validation and evaluation."""

from __future__ import annotations

from codetrials.rollout.cost import analyze_cost
from codetrials.rollout.finops import (
    default_finops_policy,
    evaluate_finops,
    finops_policy_to_yaml,
    finops_report_html,
    load_finops_policy,
    validate_finops_policy,
)
from tests.rollout_fixtures import org_evidence, scenario_evidence


def test_default_policy_validates_and_roundtrips() -> None:
    policy = default_finops_policy()
    assert validate_finops_policy(policy) == []
    assert validate_finops_policy(load_finops_policy(finops_policy_to_yaml(policy))) == []


def test_invalid_policy_rejected() -> None:
    assert validate_finops_policy({"budgets": {"monthly_total": {"limit_bucket": "bad"}}})


def test_evaluate_over_budget_emits_reason_code() -> None:
    cost = analyze_cost(scenario_evidence("high-cost-low-value"))
    policy = {"version": "1.0",
              "budgets": {"monthly_total": {"limit_bucket": "low", "action": "warn"}}}
    evaluation = evaluate_finops(policy, cost)
    assert evaluation["exceeded"] is True
    assert "BUDGET_THRESHOLD_EXCEEDED" in list(evaluation["reason_codes"])
    assert "<table" in finops_report_html(evaluation)


def test_evaluate_within_budget() -> None:
    cost = analyze_cost(org_evidence())
    policy = {"version": "1.0",
              "budgets": {"monthly_total": {"limit_bucket": "high", "action": "warn"}}}
    assert evaluate_finops(policy, cost)["exceeded"] is False
