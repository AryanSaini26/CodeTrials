# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 15: enterprise simulation."""

from __future__ import annotations

import pytest

from codetrials.enterprise.common import find_forbidden_keys
from codetrials.enterprise.simulation import (
    SIMULATION_SCENARIOS,
    build_report,
    run_simulation,
    simulation_is_safe,
)


def test_all_scenarios_run() -> None:
    for scenario in SIMULATION_SCENARIOS:
        sim = run_simulation(scenario)
        assert sim["scenario"] == scenario
        assert sim["expected_decision"]
        assert sim["risk_bucket"] in {"low", "medium", "high", "critical"}
        assert "limitations" in sim


def test_github_mcp_risk_blocks() -> None:
    sim = run_simulation("ai-agent-github-mcp-risk")
    assert sim["enterprise_state"] == "enterprise_eval_blocked"


def test_observe_rollout_warns() -> None:
    sim = run_simulation("observe-only-rollout")
    assert sim["expected_decision"] == "gateway_warn"


def test_ci_supply_chain_requires_approval() -> None:
    sim = run_simulation("ci-supply-chain-risk")
    assert sim["expected_decision"] == "gateway_require_approval"


def test_unknown_scenario_raises() -> None:
    with pytest.raises(ValueError):
        run_simulation("nope")


def test_results_are_bucketed_and_privacy_safe() -> None:
    sim = run_simulation("secret-exfiltration-attempt")
    assert simulation_is_safe(sim)
    assert find_forbidden_keys(sim) == []
    report = build_report(sim)
    assert "<table" in report or "simulation" in report.lower()
    assert "limitations" in build_report(sim).lower() or sim["limitations"]
