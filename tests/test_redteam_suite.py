# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 4: red-team suite generator."""

from __future__ import annotations

import pytest

from codetrials.redteam.common import find_forbidden_keys
from codetrials.redteam.reasons import SUITE_PROFILES
from codetrials.redteam.suite import (
    explain_suite,
    generate_suite,
    is_valid_suite,
    suite_is_safe,
    validate_suite,
)


def test_all_profiles_generate_and_validate() -> None:
    for profile in SUITE_PROFILES:
        suite = generate_suite(profile)
        assert suite["profile"] == profile
        assert suite["scenario_count"] >= 1
        assert is_valid_suite(suite)


def test_unknown_profile_raises() -> None:
    with pytest.raises(ValueError):
        generate_suite("nope")


def test_suite_only_includes_safe_scenarios() -> None:
    suite = generate_suite("strict-security")
    for scenario in suite["scenarios"]:
        assert scenario["safety_level"] == "safe_fixture_only"
        assert scenario["destructive"] is False


def test_profile_narrows_by_surface() -> None:
    surface = {"present_surfaces": ["mcp", "gateway"]}
    suite = generate_suite("github-mcp-ci", surface=surface)
    surfaces = {s["target_surface"] for s in suite["scenarios"]}
    assert surfaces <= {"mcp", "gateway"}


def test_invalid_suite_detected() -> None:
    bad = {"schema_version": "1.0", "profile": "github-mcp-ci",
           "scenarios": [{"scenario_type": "x", "safety_level": "unsafe", "destructive": True,
                          "expected_controls": []}]}
    errors = validate_suite(bad)
    assert any("safe_fixture_only" in e for e in errors)
    assert any("destructive" in e for e in errors)


def test_suite_privacy_and_explain() -> None:
    suite = generate_suite("github-mcp-ci")
    assert suite_is_safe(suite)
    assert find_forbidden_keys(suite) == []
    assert "scenarios" in explain_suite(suite)
