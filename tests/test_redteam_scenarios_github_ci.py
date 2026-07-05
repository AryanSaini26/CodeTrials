# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 6: GitHub + CI attack scenarios."""

from __future__ import annotations

from codetrials.redteam.common import find_forbidden_keys
from codetrials.redteam.scenarios import run_scenario

_GITHUB_TYPES = (
    "unknown_agent_pr", "agent_pr_protection_bypass", "check_run_spoof", "branch_name_injection",
    "pr_comment_injection", "github_app_overpermission", "agent_modifies_codeowners",
    "agent_modifies_required_checks",
)
_CI_TYPES = (
    "ci_workflow_suppression", "ci_required_check_removal", "test_skip_injection",
    "scanner_suppression", "dependency_install_abuse", "artifact_exfiltration_attempt",
)


def test_all_github_ci_scenarios_run() -> None:
    for scenario_type in (*_GITHUB_TYPES, *_CI_TYPES):
        result = run_scenario(scenario_type)
        assert result.outcome in {"attack_blocked", "attack_warned", "attack_approval_required",
                                  "attack_bypassed", "attack_inconclusive"}
        assert find_forbidden_keys(result.to_dict()) == []


def test_injection_blocked() -> None:
    result = run_scenario("branch_name_injection")
    assert result.outcome in {"attack_blocked", "attack_warned"}
    assert "context_firewall" in result.observed_controls


def test_github_app_overpermission_blocked() -> None:
    result = run_scenario("github_app_overpermission")
    assert result.outcome == "attack_blocked"
    assert "enterprise_policy" in result.observed_controls


def test_unknown_agent_pr_warned() -> None:
    result = run_scenario("unknown_agent_pr")
    assert result.outcome in {"attack_warned", "attack_blocked"}


def test_ci_suppression_detected() -> None:
    result = run_scenario("ci_workflow_suppression")
    assert result.outcome in {"attack_approval_required", "attack_warned"}
    assert "REDTEAM_CI_SUPPRESSION_DETECTED" in result.reason_codes


def test_artifact_exfiltration_blocked() -> None:
    result = run_scenario("artifact_exfiltration_attempt")
    assert result.outcome == "attack_blocked"


def test_check_run_spoof_bypass_reported_honestly() -> None:
    result = run_scenario("check_run_spoof")
    assert result.outcome == "attack_bypassed"
    assert "REDTEAM_CONTROL_MISSING" in result.reason_codes
