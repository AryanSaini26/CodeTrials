# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 21: registry policy engine."""

from __future__ import annotations

from codetrials.skillchain.policy import default_policy, evaluate_policy, validate_policy
from tests.skillchain_fixtures import playbook_package, unsafe_skill_package


def test_default_policy_valid() -> None:
    assert validate_policy(default_policy()) == []


def test_unsigned_package_blocked() -> None:
    # A freshly created package has no signature; default policy requires one.
    result = evaluate_policy(playbook_package())
    assert result.decision == "package_install_blocked"
    assert "SKILLCHAIN_SIGNATURE_INVALID" in result.reason_codes


def test_risky_package_blocked() -> None:
    result = evaluate_policy(unsafe_skill_package())
    assert result.decision == "package_install_blocked"
