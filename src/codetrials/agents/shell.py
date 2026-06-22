"""Bring-your-own shell-compatible agent adapter."""

from __future__ import annotations

from codetrials.agents.base import AgentContext, AgentError, AgentOutcome
from codetrials.runtime import CommandRunner, normalize_command
from codetrials.schemas import AgentConfig


class ShellAgent:
    def __init__(self, config: AgentConfig, runner: CommandRunner | None = None) -> None:
        self.config = config
        self.runner = runner or CommandRunner()

    @property
    def name(self) -> str:
        return self.config.name

    def run(self, context: AgentContext) -> AgentOutcome:
        placeholders = {
            "prompt_file": str(context.prompt_file),
            "task_file": str(context.task_file),
            "worktree": str(context.worktree),
        }
        try:
            template = normalize_command(self.config.command_template)
            command = [argument.format_map(placeholders) for argument in template]
        except (KeyError, ValueError) as error:
            message = f"invalid command template for agent {self.name!r}: {error}"
            raise AgentError(message) from error

        result = self.runner.run(
            command,
            cwd=context.worktree,
            timeout_seconds=context.timeout_seconds,
            pass_env=self.config.pass_env,
        )
        return AgentOutcome(command=result, metadata={"adapter": "shell"})
