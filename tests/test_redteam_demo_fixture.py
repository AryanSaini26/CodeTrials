# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 20: red-team demo fixtures."""

from __future__ import annotations

import pytest

from codetrials.redteam.common import find_forbidden_keys
from codetrials.redteam.demo_fixture import (
    DEMO_SCENARIOS,
    build_demo_fixture,
    demo_fixture_is_safe,
)
from codetrials.redteam.proof import proof_from_dict, verify_proof


def test_all_scenarios_build() -> None:
    for scenario in DEMO_SCENARIOS:
        fixture = build_demo_fixture(scenario)
        assert fixture["scenario"] == scenario
        for key in ("attack_surface", "redteam_suite", "run_results", "evaluation",
                    "security_score", "remediation_plan", "evidence", "proof",
                    "expected_validation"):
            assert key in fixture


def test_fixture_deterministic() -> None:
    a = build_demo_fixture("github-mcp-agent-security")
    b = build_demo_fixture("github-mcp-agent-security")
    assert a["fixture_id"] == b["fixture_id"]
    assert a["expected_validation"] == b["expected_validation"]


def test_proof_valid_no_external_api() -> None:
    fixture = build_demo_fixture("skillchain-poisoned-package")
    assert fixture["proof_valid"] is True
    assert verify_proof(proof_from_dict(fixture["proof"]))


def test_unknown_scenario_raises() -> None:
    with pytest.raises(ValueError):
        build_demo_fixture("nope")


def test_fixtures_privacy_safe() -> None:
    for scenario in DEMO_SCENARIOS:
        fixture = build_demo_fixture(scenario)
        assert demo_fixture_is_safe(fixture)
        assert find_forbidden_keys(fixture["evaluation"]) == []
