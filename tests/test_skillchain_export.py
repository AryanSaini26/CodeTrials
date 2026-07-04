# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phases 22-23: cross-agent export and interop."""

from __future__ import annotations

import pytest

from codetrials.skillchain.common import find_forbidden_keys
from codetrials.skillchain.export import (
    ExportError,
    export_package,
    validate_interop_manifest,
)
from tests.skillchain_fixtures import playbook_package


def test_anthropic_export_is_lossy() -> None:
    result = export_package(playbook_package(), "anthropic-skill")
    assert result.lossy
    assert "SKILL.md" in result.files
    assert result.warnings


def test_mcp_and_a2a_manifests_valid() -> None:
    for fmt, name in (("mcp-manifest", "mcp-manifest.json"), ("a2a-card", "agent-card.json")):
        result = export_package(playbook_package(), fmt)
        assert find_forbidden_keys(result.to_dict()) == []
        assert validate_interop_manifest(result.files[name]) == []


def test_unknown_format_rejected() -> None:
    with pytest.raises(ExportError):
        export_package(playbook_package(), "nope")
