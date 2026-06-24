"""Public SDK for writing custom CodeTrials agent adapters.

An adapter teaches CodeTrials how to invoke a particular coding agent. The
built-in ``shell`` adapter runs a templated command; this base class lets you
write your own with minimal boilerplate — substitute placeholders, run a
command, and return an outcome.

Example::

    from codetrials.adapters import BaseAgentAdapter, register_adapter
    from codetrials.agents.base import AgentContext, AgentOutcome


    class MyAgent(BaseAgentAdapter):
        adapter_name = "my-agent"

        def run(self, context: AgentContext) -> AgentOutcome:
            command = self.render_command(context)
            result = self.execute(command, context)
            return self.outcome(result)


    register_adapter("my-agent", MyAgent)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import ClassVar

from codetrials.agents.base import AgentContext, AgentError, AgentOutcome
from codetrials.runtime import CommandResult, CommandRunner, normalize_command
from codetrials.schemas import AgentConfig


class BaseAgentAdapter(ABC):
    """Base class that handles command templating, execution, and outcomes."""

    #: Stable identifier referenced by ``adapter:`` in suite YAML.
    adapter_name: ClassVar[str] = "base"

    def __init__(self, config: AgentConfig, runner: CommandRunner | None = None) -> None:
        self.config = config
        self.runner = runner or CommandRunner()

    @property
    def name(self) -> str:
        return self.config.name

    def placeholders(self, context: AgentContext) -> dict[str, str]:
        """Return the standard substitution variables for command templates."""
        return {
            "prompt_file": str(context.prompt_file),
            "task_file": str(context.task_file),
            "worktree": str(context.worktree),
            "run_id": context.run_id,
        }

    def render_command(
        self, context: AgentContext, *, extra: Mapping[str, str] | None = None
    ) -> list[str]:
        """Substitute placeholders into the configured ``command_template``."""
        values = self.placeholders(context)
        if extra:
            values.update(extra)
        try:
            template = normalize_command(self.config.command_template)
            return [argument.format_map(values) for argument in template]
        except (KeyError, ValueError) as error:
            raise AgentError(
                f"invalid command template for agent {self.name!r}: {error}"
            ) from error

    def execute(self, command: list[str], context: AgentContext) -> CommandResult:
        """Run a command in the worktree with the agent's environment policy."""
        return self.runner.run(
            command,
            cwd=context.worktree,
            timeout_seconds=context.timeout_seconds,
            pass_env=self.config.pass_env,
        )

    def outcome(
        self, result: CommandResult, *, metadata: Mapping[str, str] | None = None
    ) -> AgentOutcome:
        """Wrap a command result with adapter metadata."""
        merged = {"adapter": self.adapter_name}
        if metadata:
            merged.update(metadata)
        return AgentOutcome(command=result, metadata=merged)

    @abstractmethod
    def run(self, context: AgentContext) -> AgentOutcome:
        """Invoke the agent for one attempt and return its outcome."""
        raise NotImplementedError
