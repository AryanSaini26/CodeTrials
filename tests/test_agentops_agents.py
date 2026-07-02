# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the AgentOps agent registry (Phase 4)."""

from __future__ import annotations

import json

from codetrials.agentops.agents import (
    KNOWN_AGENT_IDS,
    AgentRegistry,
    build_agent,
    doctor,
    explain_agent,
    registry_from_dict,
    validate_agent,
)


def test_known_agents_present() -> None:
    for name in ("claude-code", "codex", "cursor", "copilot", "openhands",
                 "internal", "fixture-good", "fixture-risky"):
        assert name in KNOWN_AGENT_IDS


def test_build_known_agent_maps_provider_and_preset() -> None:
    claude = build_agent("claude-code")
    assert claude.provider == "anthropic"
    assert claude.preset == "claude"
    assert "edit_files" in claude.capabilities
    assert validate_agent(claude) == []


def test_unknown_agent_is_conservative() -> None:
    agent = build_agent("some-mystery-agent")
    assert agent.provider == "unknown"
    assert agent.agent_id.startswith("agent_")


def test_registry_register_is_idempotent() -> None:
    registry = AgentRegistry().register("codex").register("codex").register("cursor")
    assert len(registry.agents) == 2
    assert registry.get("codex") is not None


def test_registry_roundtrip() -> None:
    registry = AgentRegistry().register("fixture-good").register("copilot")
    restored = registry_from_dict(registry.to_dict())
    assert len(restored.agents) == 2
    assert restored.get("copilot") is not None


def test_doctor_fixture_always_ready() -> None:
    health = doctor(build_agent("fixture-good"))
    assert health.status == "ready"
    assert health.tool_available is True


def test_doctor_missing_tool_friendly_error() -> None:
    health = doctor(build_agent("codex"), env={})
    assert health.status in {"tool_missing", "credentials_missing"}
    assert "fixture mode still works" in health.note


def test_agent_public_safe() -> None:
    registry = AgentRegistry().register("claude-code").register("fixture-risky")
    blob = json.dumps(registry.to_dict())
    for forbidden in ("ANTHROPIC_API_KEY=", "sk-", "/Users/", "password"):
        assert forbidden not in blob
    assert "Claude Code" in explain_agent(build_agent("claude-code"))
