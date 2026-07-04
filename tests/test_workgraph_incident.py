# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 20: incident-learning feedback."""

from __future__ import annotations

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.incident_feedback import (
    build_incident_feedback,
    incident_feedback_from_dict,
)
from tests.workgraph_fixtures import compiled


def test_incident_linked_nodes_raise_risk() -> None:
    _, graph = compiled("payment")
    feedback = build_incident_feedback(graph)
    assert feedback.incident_linked_nodes
    assert feedback.risk_increase_bucket != "none"
    assert "WORKGRAPH_HIGH_RISK_SCOPE" in feedback.reason_codes
    assert find_forbidden_keys(feedback.to_dict()) == []
    assert incident_feedback_from_dict(feedback.to_dict()).feedback_id == feedback.feedback_id


def test_no_incident_linkage_for_docs() -> None:
    _, graph = compiled("docs")
    feedback = build_incident_feedback(graph)
    assert feedback.risk_increase_bucket in {"none", "low"}
