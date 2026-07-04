# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 15: node verification contracts."""

from __future__ import annotations

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.demo_fixture import build_demo_fixture
from codetrials.workgraph.verify import verification_from_dict
from tests.workgraph_fixtures import artifacts


def test_verified_graph() -> None:
    arts = artifacts("feature")
    verification = verification_from_dict(arts.node_verification)
    assert any(n.status == "node_verified" for n in verification.node_verifications)
    assert find_forbidden_keys(arts.node_verification) == []


def test_failed_node_is_retry_required() -> None:
    fixture = build_demo_fixture("node-retry-workflow")
    verification = verification_from_dict(fixture.artifacts.node_verification)
    assert any(n.status == "node_retry_required" for n in verification.node_verifications)
    assert "WORKGRAPH_NODE_VERIFICATION_FAILED" in verification.reason_codes


def test_human_required_state() -> None:
    fixture = build_demo_fixture("security-fix-workflow")
    verification = verification_from_dict(fixture.artifacts.node_verification)
    assert any(n.status == "node_human_required" for n in verification.node_verifications)
