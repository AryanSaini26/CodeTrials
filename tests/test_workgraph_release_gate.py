# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 19: release gate."""

from __future__ import annotations

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.demo_fixture import build_demo_fixture
from codetrials.workgraph.release_gate import release_gate_from_dict


def _gate(scenario: str):
    return release_gate_from_dict(build_demo_fixture(scenario).artifacts.release_gate)


def test_low_risk_allowed_or_hold() -> None:
    gate = _gate("fullstack-feature-workflow")
    assert gate.decision in {"release_allowed", "release_hold"}
    assert find_forbidden_keys(gate.to_dict()) == []


def test_high_risk_requires_approval() -> None:
    gate = _gate("payment-release-gated")
    assert gate.decision in {"release_requires_approval", "release_hold", "release_blocked"}


def test_conflict_blocks_release() -> None:
    gate = _gate("integration-conflict-workflow")
    assert gate.decision == "release_blocked"
    assert "WORKGRAPH_RELEASE_GATE_BLOCKED" in gate.reason_codes
