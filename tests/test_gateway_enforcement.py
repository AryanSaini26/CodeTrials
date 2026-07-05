# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 16: quarantine and kill switch."""

from __future__ import annotations

import pytest

from codetrials.gateway.common import find_forbidden_keys
from codetrials.gateway.enforcement import EnforcementError, kill_session, quarantine_tool


def test_quarantine_requires_confirm() -> None:
    with pytest.raises(EnforcementError):
        quarantine_tool("tool-x", confirm=False)
    event = quarantine_tool("tool-x", reason="tool-poisoning", confirm=True)
    assert event.status == "tool_quarantined"
    assert find_forbidden_keys(event.to_dict()) == []


def test_kill_requires_confirm() -> None:
    with pytest.raises(EnforcementError):
        kill_session("session-x", confirm=False)
    event = kill_session("session-x", reason="policy-violation", confirm=True)
    assert event.decision == "gateway_kill_session"


def test_kill_agent() -> None:
    event = kill_session("agent-x", subject_type="agent", reason="compromised-agent", confirm=True)
    assert event.status == "agent_killed"
