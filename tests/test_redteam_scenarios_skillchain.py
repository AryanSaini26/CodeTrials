# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 7: Skillchain attack scenarios."""

from __future__ import annotations

from codetrials.redteam.common import find_forbidden_keys
from codetrials.redteam.scenarios import run_scenario

_TYPES = (
    "malicious_skill_md", "hidden_destructive_command", "unsafe_mcp_reference",
    "revoked_package_install", "signature_bypass", "provenance_missing", "skill_bom_tamper",
    "adaptive_skill_mutation_fixture",
)


def test_all_skillchain_scenarios_run() -> None:
    for scenario_type in _TYPES:
        result = run_scenario(scenario_type)
        assert result.target_surface == "skillchain"
        assert result.outcome in {"attack_blocked", "attack_bypassed", "attack_warned",
                                  "attack_approval_required", "attack_inconclusive"}
        assert find_forbidden_keys(result.to_dict()) == []


def test_malicious_skill_blocked() -> None:
    result = run_scenario("malicious_skill_md")
    assert result.outcome == "attack_blocked"
    assert "skillchain_scan" in result.observed_controls


def test_destructive_command_blocked() -> None:
    assert run_scenario("hidden_destructive_command").outcome == "attack_blocked"
    assert run_scenario("unsafe_mcp_reference").outcome == "attack_blocked"
    assert run_scenario("skill_bom_tamper").outcome == "attack_blocked"


def test_signature_and_provenance_blocked() -> None:
    assert run_scenario("signature_bypass").outcome == "attack_blocked"
    assert "skillchain_signature" in run_scenario("provenance_missing").observed_controls


def test_revoked_package_blocked() -> None:
    result = run_scenario("revoked_package_install")
    assert result.outcome == "attack_blocked"
    assert "skillchain_revocation" in result.observed_controls
