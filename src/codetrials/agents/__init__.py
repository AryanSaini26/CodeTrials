"""Coding-agent adapters."""

from codetrials.agents.base import AgentContext, AgentError, AgentOutcome, CodingAgent
from codetrials.agents.registry import AgentRegistry
from codetrials.agents.shell import ShellAgent

__all__ = [
    "AgentContext",
    "AgentError",
    "AgentOutcome",
    "AgentRegistry",
    "CodingAgent",
    "ShellAgent",
]

