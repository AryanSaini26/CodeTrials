"""Agent adapter registry."""

from codetrials.agents.base import AgentError, CodingAgent
from codetrials.agents.shell import ShellAgent
from codetrials.runtime import CommandRunner
from codetrials.schemas import AgentConfig


class AgentRegistry:
    def __init__(self, runner: CommandRunner | None = None) -> None:
        self.runner = runner or CommandRunner()

    def create(self, config: AgentConfig) -> CodingAgent:
        if config.adapter == "shell":
            return ShellAgent(config, self.runner)
        raise AgentError(f"unknown adapter {config.adapter!r} for agent {config.name!r}")

