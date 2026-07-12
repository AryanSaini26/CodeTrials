# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 6: co-active agent change risk."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.change.common import find_forbidden_keys
from codetrials.change.conflicts import analyze_conflicts, explain_conflicts

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "change" / "coactive-change-risk.json"


def test_conflict_fixture_analyzes_source_free() -> None:
    result = analyze_conflicts(json.loads(_FIX.read_text(encoding="utf-8")))
    assert result["coactive_changes_present"] is True
    assert result["overall_conflict_risk_bucket"] == "high"
    assert result["cross_agent_overlap_bucket"] == "high"
    assert find_forbidden_keys(result) == []


def test_no_conflict_is_low() -> None:
    result = analyze_conflicts(None)
    assert result["coactive_changes_present"] is False
    assert result["overall_conflict_risk_bucket"] == "low"


def test_same_agent_overlap() -> None:
    result = analyze_conflicts({"coactive_changes_present": True, "same_agent_overlap": "critical"})
    assert result["same_agent_overlap_bucket"] == "critical"
    assert result["overall_conflict_risk_bucket"] == "critical"


def test_dependency_and_ci_conflict() -> None:
    result = analyze_conflicts(
        {"coactive_changes_present": True, "dependency_conflict": "high", "ci_conflict": True})
    assert result["dependency_conflict_bucket"] == "high"
    assert result["ci_conflict_bucket"] == "high"


def test_unknown_signals_raise_uncertainty() -> None:
    result = analyze_conflicts({
        "coactive_changes_present": True, "same_agent_overlap": "weird",
        "cross_agent_overlap": "weird", "dependency_conflict": "weird"})
    assert result["uncertainty_bucket"] == "high"


def test_forbidden_input_dropped() -> None:
    result = analyze_conflicts(
        {"coactive_changes_present": True, "diff": "code", "repo_name": "acme/app"})
    assert find_forbidden_keys(result) == []
    assert "acme/app" not in json.dumps(result)


def test_explain() -> None:
    assert "no overlapping" in explain_conflicts(analyze_conflicts(None)).lower()
    result = analyze_conflicts(json.loads(_FIX.read_text(encoding="utf-8")))
    assert "present" in explain_conflicts(result)
