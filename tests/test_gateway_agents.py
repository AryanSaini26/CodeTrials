# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 3: agent identity."""

from __future__ import annotations

from codetrials.gateway.agents import register_agent, set_status, validate_agent, verify_agent
from codetrials.gateway.common import find_forbidden_keys


def test_register_and_verify() -> None:
    agent = verify_agent(register_agent("claude-code"))
    assert agent.agent_id.startswith("ctagent_")
    assert agent.provider == "anthropic"
    assert agent.status == "agent_verified"
    assert validate_agent(agent) == []
    assert find_forbidden_keys(agent.to_dict()) == []


def test_unknown_provider_untrusted() -> None:
    agent = verify_agent(register_agent("mystery-agent"))
    assert agent.status == "agent_untrusted"


def test_suspend() -> None:
    agent = set_status(register_agent("claude-code"), "agent_suspended")
    assert agent.status == "agent_suspended"
