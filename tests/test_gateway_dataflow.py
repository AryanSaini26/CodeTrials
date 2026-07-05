# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 13: data-flow control."""

from __future__ import annotations

from codetrials.gateway.common import find_forbidden_keys
from codetrials.gateway.dataflow import analyze_dataflow, dataflow_from_dict, evaluate_dataflow
from tests.gateway_fixtures import EXFIL_TRACE


def test_secret_to_network_blocked() -> None:
    analysis = analyze_dataflow(EXFIL_TRACE)
    assert analysis.decision == "gateway_dataflow_blocked"
    assert find_forbidden_keys(analysis.to_dict()) == []
    assert evaluate_dataflow(analysis)["blocked_edges"]
    assert dataflow_from_dict(analysis.to_dict()).dataflow_id == analysis.dataflow_id


def test_safe_flow_allowed() -> None:
    analysis = analyze_dataflow({"session": "s", "steps": [
        {"from_label": "repo_internal", "to_tool_category": "github",
         "permission_category": "github_pr_create"}]})
    assert analysis.decision == "gateway_allow"
