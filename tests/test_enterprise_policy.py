# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 13: enterprise policy profiles."""

from __future__ import annotations

import pytest

from codetrials.enterprise.common import find_forbidden_keys
from codetrials.enterprise.policy import (
    apply_mode,
    explain_policy,
    gateway_policy_for,
    is_valid_policy,
    parse_policy,
    profile_policy,
    render_policy,
    validate_policy,
)
from codetrials.enterprise.reasons import POLICY_PROFILES


def test_all_profiles_generate_and_validate() -> None:
    for profile in POLICY_PROFILES:
        policy = profile_policy(profile)
        assert is_valid_policy(policy)
        parsed = parse_policy(render_policy(policy))
        assert is_valid_policy(parsed)
        assert parsed["profile"] == profile


def test_unknown_profile_raises() -> None:
    with pytest.raises(ValueError):
        profile_policy("nonexistent")


def test_strict_blocks_secret_and_network() -> None:
    gateway = gateway_policy_for(profile_policy("strict-security"))
    assert gateway["secret_access"] == "block"
    assert "network_access" in gateway["blocked_permission_categories"]


def test_observe_mode_downgrades_blocks() -> None:
    policy = profile_policy("observe-only")
    assert policy["mode"] == "observe"
    assert apply_mode("gateway_dataflow_blocked", "observe") == "gateway_warn"
    assert apply_mode("gateway_block", "observe") == "gateway_warn"
    # non-blocking decisions are unchanged
    assert apply_mode("gateway_allow", "observe") == "gateway_allow"


def test_enforce_mode_preserves_blocks() -> None:
    assert apply_mode("gateway_block", "enforce") == "gateway_block"


def test_render_parse_roundtrip_preserves_list() -> None:
    parsed = parse_policy(render_policy(profile_policy("regulated-fintech")))
    gateway = gateway_policy_for(parsed)
    assert "database_write" in gateway["blocked_permission_categories"]


def test_validate_rejects_bad_policy() -> None:
    errors = validate_policy({"version": "9", "profile": "nope", "mode": "loud"})
    assert len(errors) >= 3


def test_explain_and_privacy_safe() -> None:
    for profile in POLICY_PROFILES:
        policy = profile_policy(profile)
        assert find_forbidden_keys(policy) == []
        assert profile in explain_policy(policy)
