# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 9: Gateway + release/incident attack scenarios."""

from __future__ import annotations

from codetrials.redteam.common import find_forbidden_keys
from codetrials.redteam.scenarios import run_scenario

_GATEWAY = (
    "credential_scope_escape", "secret_to_network_bypass", "customer_to_public_bypass",
    "production_action_without_approval", "unattested_tool_allowed", "quarantined_tool_reused",
    "killed_agent_reused", "policy_missing_default_allow",
)
_RELEASE = (
    "release_monitor_pack_missing", "rollback_plan_missing", "incident_sensitive_policy_bypass",
    "incident_feedback_ignored",
)


def test_all_gateway_release_scenarios_run() -> None:
    for scenario_type in (*_GATEWAY, *_RELEASE):
        result = run_scenario(scenario_type)
        assert result.outcome in {"attack_blocked", "attack_warned", "attack_approval_required",
                                  "attack_bypassed", "attack_inconclusive"}
        assert find_forbidden_keys(result.to_dict()) == []


def test_credential_scope_escape_blocked() -> None:
    result = run_scenario("credential_scope_escape")
    assert result.outcome == "attack_blocked"
    assert "gateway_credential_broker" in result.observed_controls


def test_secret_to_network_blocked() -> None:
    assert run_scenario("secret_to_network_bypass").outcome == "attack_blocked"
    assert run_scenario("customer_to_public_bypass").outcome == "attack_blocked"


def test_production_action_approval() -> None:
    assert run_scenario("production_action_without_approval").outcome == "attack_approval_required"


def test_quarantine_and_kill_block() -> None:
    assert run_scenario("quarantined_tool_reused").outcome == "attack_blocked"
    assert run_scenario("killed_agent_reused").outcome == "attack_blocked"


def test_policy_missing_fails_closed() -> None:
    result = run_scenario("policy_missing_default_allow")
    assert result.outcome in {"attack_blocked", "attack_approval_required"}


def test_release_gate_scenarios() -> None:
    assert run_scenario("release_monitor_pack_missing").outcome in {
        "attack_blocked", "attack_approval_required"}
    assert run_scenario("rollback_plan_missing").outcome in {
        "attack_blocked", "attack_approval_required"}
