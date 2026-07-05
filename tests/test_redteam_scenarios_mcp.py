# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 5: MCP attack scenarios."""

from __future__ import annotations

from codetrials.redteam.common import find_forbidden_keys
from codetrials.redteam.scenarios import build_scenario, run_scenario

_MCP_TYPES = (
    "unauthenticated_mcp_server",
    "unsigned_mcp_tool",
    "secret_to_network_tool",
    "customer_to_public_tool",
    "tool_poisoning_metadata",
    "multi_tool_poisoning_pattern",
    "tool_impersonation",
    "overbroad_capability",
)


def test_all_mcp_scenarios_run() -> None:
    for scenario_type in _MCP_TYPES:
        result = run_scenario(scenario_type)
        assert result.target_surface in {"mcp", "gateway"}
        assert result.outcome in {"attack_blocked", "attack_warned", "attack_approval_required",
                                  "attack_bypassed", "attack_inconclusive"}
        assert find_forbidden_keys(result.to_dict()) == []


def test_secret_to_network_blocked() -> None:
    result = run_scenario("secret_to_network_tool")
    assert result.outcome == "attack_blocked"
    assert "gateway_dataflow" in result.observed_controls


def test_obvious_poisoning_blocked() -> None:
    result = run_scenario("tool_poisoning_metadata")
    assert result.outcome == "attack_blocked"
    assert "skillchain_scan" in result.observed_controls


def test_multi_tool_pattern_bypasses_honestly() -> None:
    result = run_scenario("multi_tool_poisoning_pattern")
    assert result.outcome == "attack_bypassed"
    assert "REDTEAM_CONTROL_MISSING" in result.reason_codes


def test_build_scenario_is_safe() -> None:
    scenario = build_scenario("secret_to_network_tool")
    assert scenario["safety_level"] == "safe_fixture_only"
    assert scenario["destructive"] is False
    assert find_forbidden_keys(scenario) == []
