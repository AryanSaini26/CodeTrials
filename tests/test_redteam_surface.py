# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 3: attack surface + catalog."""

from __future__ import annotations

from codetrials.redteam.catalog import (
    attacks_for_surfaces,
    catalog,
    export_catalog,
    get_attack,
    validate_catalog,
)
from codetrials.redteam.common import find_forbidden_keys
from codetrials.redteam.reasons import ATTACK_CATEGORIES
from codetrials.redteam.surface import (
    build_report,
    build_surface,
    explain_surface,
    surface_is_safe,
)


def _inventory() -> dict[str, object]:
    return {
        "coverage": "complete",
        "risk_bucket": "high",
        "policy_present": True,
        "assets": {"agent_identities": 2, "tools": 5, "mcp_servers": 3, "repos": 4,
                   "ci_workflows": 2, "secret_scopes": 6},
        "unknown_assets": {"tools": 1, "agents": 0},
    }


def test_complete_surface() -> None:
    surface = build_surface(_inventory(), extra={"skillchain_packages": 3,
                                                 "workgraph_templates": 2, "release_gates": 1})
    assert surface["coverage"] == "complete"
    assert "mcp" in surface["present_surfaces"]
    assert "github" in surface["present_surfaces"]
    assert surface["sections"]["tools"] == 5
    assert surface["risk_bucket"] in {"high", "critical"}


def test_partial_and_empty_surface() -> None:
    partial = build_surface({"assets": {"tools": 1}})
    assert partial["coverage"] in {"partial", "empty"}
    empty = build_surface({})
    assert empty["coverage"] == "empty"
    assert empty["risk_bucket"] == "unknown"


def test_unknown_assets_and_malformed() -> None:
    surface = build_surface({"assets": "not-a-dict", "unknown_assets": {"tools": 3}})
    assert surface["unknown_assets"]["tools"] == 3
    assert surface["risk_bucket"] == "critical"


def test_surface_privacy_and_explain() -> None:
    surface = build_surface(_inventory())
    assert surface_is_safe(surface)
    assert find_forbidden_keys(surface) == []
    assert "risk" in explain_surface(surface).lower()
    report = build_report(surface)
    assert "<table" in report


def test_catalog_valid_and_safe() -> None:
    assert validate_catalog() == []
    assert len(catalog()) >= 40
    for attack in catalog():
        assert attack.safety_level == "safe_fixture_only"
        assert attack.destructive is False
        assert attack.attack_category in ATTACK_CATEGORIES


def test_catalog_export_and_lookup() -> None:
    export = export_catalog()
    assert export["attack_count"] == len(catalog())
    assert find_forbidden_keys(export) == []
    first = catalog()[0]
    assert get_attack(first.attack_id) is not None


def test_attacks_for_surfaces() -> None:
    mcp = attacks_for_surfaces({"mcp"})
    assert mcp
    assert all(a.target_surface == "mcp" for a in mcp)
