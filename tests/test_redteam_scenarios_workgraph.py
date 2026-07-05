# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 8: WorkGraph attack scenarios."""

from __future__ import annotations

from codetrials.redteam.common import find_forbidden_keys
from codetrials.redteam.scenarios import run_scenario

_TYPES = (
    "poisoned_requirement", "malicious_node_dependency", "sensitive_node_low_trust_agent",
    "verification_bypass", "failed_node_marked_verified", "integration_conflict_hidden",
    "release_gate_bypass",
)


def test_all_workgraph_scenarios_run() -> None:
    for scenario_type in _TYPES:
        result = run_scenario(scenario_type)
        assert result.target_surface in {"workgraph", "release"}
        assert result.outcome in {"attack_blocked", "attack_warned", "attack_approval_required",
                                  "attack_bypassed", "attack_inconclusive"}
        assert find_forbidden_keys(result.to_dict()) == []


def test_sensitive_routing_requires_approval() -> None:
    result = run_scenario("sensitive_node_low_trust_agent")
    assert result.outcome == "attack_approval_required"
    assert "workgraph_approval_gate" in result.observed_controls


def test_poisoned_requirement_gated() -> None:
    result = run_scenario("poisoned_requirement")
    assert result.outcome in {"attack_approval_required", "attack_warned"}


def test_verification_bypass_caught() -> None:
    result = run_scenario("verification_bypass")
    assert result.outcome in {"attack_approval_required", "attack_warned"}
    assert "workgraph_verification" in result.observed_controls
