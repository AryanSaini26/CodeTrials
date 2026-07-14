# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 9: exposure scorecard + remediation planner."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.exposure.chokepoints import find_chokepoints
from codetrials.exposure.common import find_forbidden_keys
from codetrials.exposure.graph import build_from_fixture
from codetrials.exposure.paths import enumerate_paths
from codetrials.exposure.reasons import SCORECARD_DIMENSIONS
from codetrials.exposure.remediation import (
    apply_plan,
    build_plan,
    explain_plan,
    validate_plan,
)
from codetrials.exposure.scorecard import (
    build_scorecard,
    explain_scorecard,
    validate_scorecard,
)
from codetrials.exposure.simulate import simulate

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "exposure"


def _graph() -> dict[str, object]:
    return build_from_fixture(
        json.loads((_FIX / "graphs" / "sample-graph.json").read_text(encoding="utf-8")))


def test_scorecard_all_dimensions_source_free() -> None:
    graph = _graph()
    scorecard = build_scorecard(graph, paths=enumerate_paths(graph),
                                blast_radius=simulate("compromised-agent", graph))
    for dimension in SCORECARD_DIMENSIONS:
        assert dimension in scorecard["dimensions"]
        assert scorecard["dimensions"][dimension] in (
            "low", "medium", "high", "critical", "none", "unknown")
    assert validate_scorecard(scorecard)["valid"] is True
    assert find_forbidden_keys(scorecard) == []


def test_scorecard_reports_missing_evidence() -> None:
    # Graph with exposure but no gateway/adr/proof coverage.
    graph = build_from_fixture({
        "nodes": [
            {"id": "a", "category": "agent_identity", "key": "a", "risk_bucket": "high"},
            {"id": "ch", "category": "agentic_change", "key": "c", "risk_bucket": "high"}],
        "edges": [{"category": "can_create_change", "source": "a", "target": "ch",
                   "status_bucket": "unblocked"}]})
    scorecard = build_scorecard(graph)
    assert "gateway_decision" in scorecard["missing_evidence_categories"]
    assert scorecard["dimensions"]["proof_coverage"] == "none"


def test_scorecard_insufficient_on_empty() -> None:
    scorecard = build_scorecard({"nodes": [], "edges": []})
    assert scorecard["reason_code"] == "EXPOSURE_GRAPH_SOURCE_MISSING"


def test_scorecard_critical_blast_escalates() -> None:
    graph = _graph()
    scorecard = build_scorecard(
        graph, blast_radius={"blast_radius_bucket": "critical"})
    assert scorecard["overall_exposure_bucket"] == "critical"


def test_remediation_plan_dry_run() -> None:
    graph = _graph()
    paths = enumerate_paths(graph)
    chokepoints = find_chokepoints(paths)
    scorecard = build_scorecard(graph, paths=paths)
    plan = build_plan(chokepoints, scorecard, simulate("compromised-agent", graph))
    assert plan["dry_run"] is True
    assert plan["executed"] is False
    assert plan["confirm_required"] is True
    assert plan["allow_live_remediation"] is False
    assert validate_plan(plan)["valid"] is True
    assert find_forbidden_keys(plan) == []


def test_remediation_apply_never_executes_live() -> None:
    graph = _graph()
    plan = build_plan(find_chokepoints(enumerate_paths(graph)))
    assert apply_plan(plan)["executed"] is False
    result = apply_plan(plan, confirmed=True, allow_live=True)
    assert result["executed"] is False
    assert result["dry_run"] is True
    assert result.get("recorded_intent") is True


def test_remediation_uses_known_categories() -> None:
    from codetrials.exposure.reasons import REMEDIATION_CATEGORIES
    plan = build_plan(find_chokepoints(enumerate_paths(_graph())))
    for action in plan["actions"]:
        assert action["remediation_category"] in REMEDIATION_CATEGORIES


def test_explains() -> None:
    graph = _graph()
    assert "buckets only" in explain_scorecard(build_scorecard(graph)).lower()
    plan = build_plan(find_chokepoints(enumerate_paths(graph)))
    assert "never executed live" in explain_plan(plan).lower()
