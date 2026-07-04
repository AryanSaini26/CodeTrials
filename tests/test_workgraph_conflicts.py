# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 17: conflict and dependency manager."""

from __future__ import annotations

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.conflicts import conflicts_from_dict, detect_conflicts, resolve_plan
from codetrials.workgraph.demo_fixture import build_demo_fixture


def test_declared_conflict_blocks_integration() -> None:
    fixture = build_demo_fixture("integration-conflict-workflow")
    report = detect_conflicts(fixture.graph)
    assert report.conflicts
    assert report.blocks_integration
    assert "WORKGRAPH_INTEGRATION_CONFLICT" in report.reason_codes
    assert find_forbidden_keys(report.to_dict()) == []


def test_resolve_plan_and_roundtrip() -> None:
    fixture = build_demo_fixture("integration-conflict-workflow")
    report = detect_conflicts(fixture.graph)
    plan = resolve_plan(report)
    assert plan["resolution_steps"]
    assert conflicts_from_dict(report.to_dict()).conflicts_id == report.conflicts_id
