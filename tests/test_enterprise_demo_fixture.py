# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 24: enterprise demo fixtures."""

from __future__ import annotations

import pytest

from codetrials.enterprise.common import find_forbidden_keys
from codetrials.enterprise.demo_fixture import (
    DEMO_SCENARIOS,
    build_demo_fixture,
    demo_fixture_is_safe,
)
from codetrials.enterprise.proof import proof_from_dict, verify_proof


def test_all_scenarios_build() -> None:
    for scenario in DEMO_SCENARIOS:
        fixture = build_demo_fixture(scenario)
        assert fixture["scenario"] == scenario
        for key in ("github_agent_activity", "mcp_inventory", "ci_events", "secrets_provider",
                    "evaluation", "audit_log", "proof", "expected_decision"):
            assert key in fixture


def test_fixture_is_deterministic() -> None:
    a = build_demo_fixture("ai-agent-github-mcp-risk")
    b = build_demo_fixture("ai-agent-github-mcp-risk")
    assert a["fixture_id"] == b["fixture_id"]
    assert a["expected_decision"] == b["expected_decision"]


def test_proof_valid_and_no_external_api() -> None:
    fixture = build_demo_fixture("ai-agent-github-mcp-risk")
    assert fixture["proof_valid"] is True
    assert verify_proof(proof_from_dict(fixture["proof"]))


def test_expected_decision_present() -> None:
    fixture = build_demo_fixture("strict-policy-rollout")
    assert fixture["expected_decision"]


def test_unknown_scenario_raises() -> None:
    with pytest.raises(ValueError):
        build_demo_fixture("nope")


def test_fixtures_are_privacy_safe() -> None:
    for scenario in DEMO_SCENARIOS:
        fixture = build_demo_fixture(scenario)
        assert demo_fixture_is_safe(fixture)
        assert find_forbidden_keys(fixture["evaluation"]) == []
