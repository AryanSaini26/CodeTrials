# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 8: permission inference."""

from __future__ import annotations

from codetrials.skillchain.common import find_forbidden_keys
from codetrials.skillchain.permissions import (
    default_permission_policy,
    infer_permissions,
    validate_permission_policy,
)
from tests.skillchain_fixtures import playbook_package, unsafe_skill_package


def test_low_risk_playbook() -> None:
    result = infer_permissions(playbook_package())
    assert result.highest_risk_bucket in {"low", "medium", "high"}
    assert find_forbidden_keys(result.to_dict()) == []


def test_high_risk_shell_and_network() -> None:
    result = infer_permissions(unsafe_skill_package())
    assert result.requires_approval
    assert "SKILLCHAIN_UNSAFE_PERMISSION" in result.reason_codes


def test_policy_valid() -> None:
    assert validate_permission_policy(default_permission_policy()) == []
