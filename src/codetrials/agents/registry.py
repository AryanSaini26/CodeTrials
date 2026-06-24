"""Agent adapter registry."""

from codetrials.agents.base import CodingAgent
from codetrials.runtime import CommandRunner
from codetrials.schemas import AgentConfig


class AgentRegistry:
    def __init__(self, runner: CommandRunner | None = None) -> None:
        self.runner = runner or CommandRunner()

    def create(self, config: AgentConfig) -> CodingAgent:
        # Imported lazily so the adapter registry (which imports ShellAgent) is
        # fully initialized before we resolve a factory.
        from codetrials.adapters import build_agent

        return build_agent(config, self.runner)

