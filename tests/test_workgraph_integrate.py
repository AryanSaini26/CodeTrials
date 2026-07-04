# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 18: integration branch / PR package builder."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.conflicts import conflicts_from_dict
from codetrials.workgraph.demo_fixture import build_demo_fixture
from codetrials.workgraph.integrate import (
    build_integration_package,
    plan_integration,
    render_check_run,
    verify_integration,
)
from codetrials.workgraph.verify import verification_from_dict


def _pieces(scenario: str):
    fixture = build_demo_fixture(scenario)
    verification = verification_from_dict(fixture.artifacts.node_verification)
    conflicts = conflicts_from_dict(fixture.artifacts.conflicts)
    plan = plan_integration(fixture.graph, verification, conflicts)
    return fixture, plan, verify_integration(plan), conflicts


def test_clean_integration_package(tmp_path: Path) -> None:
    fixture, plan, verification, conflicts = _pieces("backend-feature-workflow")
    out = build_integration_package(tmp_path / "pr", fixture.graph, plan, verification, conflicts)
    assert (out / "pr-body.md").is_file()
    assert (out / "check-run.json").is_file()
    for p in out.glob("*.json"):
        assert find_forbidden_keys(json.loads(p.read_text(encoding="utf-8"))) == []


def test_conflict_blocks_integration() -> None:
    _, plan, verification, _ = _pieces("integration-conflict-workflow")
    assert plan.blocked_by_conflicts
    assert verification.integration_status == "integration_failed"
    assert render_check_run(verification)["conclusion"] == "failure"
