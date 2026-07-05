# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 19: incident integration."""

from __future__ import annotations

from codetrials.gateway.common import find_forbidden_keys
from codetrials.gateway.incident_link import build_incident_feedback, incident_feedback_from_dict


def test_blocked_flow_creates_signal() -> None:
    feedback = build_incident_feedback(
        call_decision={"decision": "gateway_dataflow_blocked",
                       "reason_codes": ["GATEWAY_SECRET_TO_NETWORK_BLOCKED"]},
        dataflow={"decision": "gateway_dataflow_blocked"},
        quarantine={"reason_code": "GATEWAY_MCP_TOOL_POISONING_RISK"},
        kill_event={"kill_id": "k1"})
    assert feedback.risk_increase_bucket == "high"
    assert feedback.signals
    assert find_forbidden_keys(feedback.to_dict()) == []
    assert incident_feedback_from_dict(feedback.to_dict()).feedback_id == feedback.feedback_id


def test_no_incident() -> None:
    feedback = build_incident_feedback(call_decision={"decision": "gateway_allow"})
    assert feedback.risk_increase_bucket == "none"
