# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 4: enterprise configuration model."""

from __future__ import annotations

from codetrials.enterprise.common import find_forbidden_keys
from codetrials.enterprise.config import (
    default_config,
    is_valid_config,
    parse_config,
    render_config,
    validate_config,
)


def test_default_config_is_valid() -> None:
    config = default_config()
    assert is_valid_config(config)
    assert config["privacy_mode"] == "aggregate_only"
    assert config["deployment_mode"] == "local_self_hosted"


def test_render_and_parse_roundtrip() -> None:
    config = default_config()
    text = render_config(config)
    parsed = parse_config(text)
    assert parsed["version"] == "1.0"
    assert parsed["deployment_mode"] == "local_self_hosted"
    assert parsed["integrations"]["github_app"] == "enabled"
    assert parsed["policies"]["default_profile"] == "github-mcp-ci"
    assert is_valid_config(parsed)


def test_invalid_config_fails() -> None:
    bad = {
        "version": "9.9",
        "deployment_mode": "cloud_hosted",
        "privacy_mode": "raw",
        "integrations": {"github_app": "maybe"},
        "policies": {"default_profile": "nonsense"},
    }
    errors = validate_config(bad)
    assert len(errors) >= 4
    assert not is_valid_config(bad)


def test_missing_sections_fail() -> None:
    errors = validate_config({"version": "1.0", "deployment_mode": "local_self_hosted",
                              "privacy_mode": "aggregate_only"})
    assert any("integrations" in e for e in errors)
    assert any("policies" in e for e in errors)


def test_config_is_privacy_safe() -> None:
    assert find_forbidden_keys(default_config()) == []
