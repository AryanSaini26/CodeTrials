# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 17: session and trace integration."""

from __future__ import annotations

from codetrials.gateway.common import find_forbidden_keys
from codetrials.gateway.sessions import ingest_session, link_trace, session_from_dict

_SESSION = {"session_id": "session_risky_001", "agent": "claude-code", "risk_bucket": "high",
            "events": [{"kind": "tool_call", "decision": "gateway_allow"},
                       {"kind": "tool_call", "decision": "gateway_dataflow_blocked"}]}


def test_ingest_and_link() -> None:
    session = ingest_session(_SESSION)
    assert session.event_count == 2
    assert session.decision_buckets.get("gateway_dataflow_blocked") == 1
    assert find_forbidden_keys(session.to_dict()) == []
    link = link_trace(session, agentops_trace={"trace_id": "t"})
    assert link.agentops_trace_hash
    assert session_from_dict(session.to_dict()).session_id == session.session_id
