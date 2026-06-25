"""Coding-agent adapters."""

from codetrials.agents.base import AgentContext, AgentError, AgentOutcome, CodingAgent
from codetrials.agents.passport import (
    AgentPassport,
    RoutingRecommendation,
    create_passport,
    explain_passport,
    load_passport,
    route_agents,
    routing_report_json,
    verify_passport,
    write_passport,
)
from codetrials.agents.presets import AgentPreset, preset_names, render_preset
from codetrials.agents.registry import AgentRegistry
from codetrials.agents.shell import ShellAgent

__all__ = [
    "AgentContext",
    "AgentError",
    "AgentOutcome",
    "AgentPassport",
    "AgentPreset",
    "AgentRegistry",
    "CodingAgent",
    "RoutingRecommendation",
    "ShellAgent",
    "create_passport",
    "explain_passport",
    "load_passport",
    "preset_names",
    "render_preset",
    "route_agents",
    "routing_report_json",
    "verify_passport",
    "write_passport",
]
