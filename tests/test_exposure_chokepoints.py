# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false, reportPrivateUsage=false
"""Batch 7: control choke-point finder."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.exposure.chokepoints import (
    explain_chokepoints,
    find_chokepoints,
    validate_chokepoints,
)
from codetrials.exposure.common import find_forbidden_keys
from codetrials.exposure.graph import build_from_fixture
from codetrials.exposure.paths import enumerate_paths

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "exposure"


def _paths() -> dict[str, object]:
    graph = build_from_fixture(
        json.loads((_FIX / "graphs" / "sample-graph.json").read_text(encoding="utf-8")))
    return enumerate_paths(graph)


def test_chokepoints_found_source_free() -> None:
    result = find_chokepoints(_paths())
    assert result["chokepoint_count"] >= 1
    assert result["reason_code"] == "EXPOSURE_CHOKEPOINTS_READY"
    assert validate_chokepoints(result)["valid"] is True
    assert find_forbidden_keys(result) == []


def test_chokepoints_ranked_by_impact() -> None:
    from codetrials.exposure.chokepoints import _impact_rank
    chokepoints = find_chokepoints(_paths())["chokepoints"]
    impacts = [_impact_rank(c["impact_bucket"]) for c in chokepoints]
    assert impacts == sorted(impacts, reverse=True)


def test_chokepoints_use_known_categories() -> None:
    from codetrials.exposure.reasons import CHOKEPOINT_CATEGORIES
    for c in find_chokepoints(_paths())["chokepoints"]:
        assert c["choke_point_category"] in CHOKEPOINT_CATEGORIES
        assert c["impact_bucket"] in ("none", "low", "medium", "high")


def test_no_risky_paths_yields_no_chokepoints() -> None:
    result = find_chokepoints({"paths": [
        {"risk_bucket": "low", "status_bucket": "gated", "node_category_sequence": ["proof"]}]})
    assert result["chokepoint_count"] == 0
    assert result["top_choke_point_category"] == "none"


def test_blocked_path_not_counted() -> None:
    result = find_chokepoints({"paths": [
        {"risk_bucket": "critical", "status_bucket": "blocked",
         "node_category_sequence": ["mcp_tool"]}]})
    assert result["chokepoint_count"] == 0


def test_privacy_violation_flagged() -> None:
    result = validate_chokepoints({"chokepoints": [], "repo_name": "acme/app"})
    assert result["reason_code"] == "EXPOSURE_PRIVACY_VIOLATION"


def test_explain_says_recommends_only() -> None:
    assert "recommends only" in explain_chokepoints(find_chokepoints(_paths())).lower()
