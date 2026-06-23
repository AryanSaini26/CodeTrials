"""Coding-agent adapters."""

from codetrials.agents.base import AgentContext, AgentError, AgentOutcome, CodingAgent
from codetrials.agents.presets import AgentPreset, preset_names, render_preset
from codetrials.agents.registry import AgentRegistry
from codetrials.agents.shell import ShellAgent

__all__ = [
    "AgentContext",
    "AgentError",
    "AgentOutcome",
    "AgentPreset",
    "AgentRegistry",
    "CodingAgent",
    "ShellAgent",
    "preset_names",
    "render_preset",
]
