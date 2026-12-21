from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from threading import Event

import pytest

from codetrials.adapters import (
    BaseAgentAdapter,
    adapter_class_name,
    build_agent,
    register_adapter,
    registered_adapters,
    render_adapter_template,
    unregister_adapter,
)
from codetrials.agents.base import AgentContext, AgentError, AgentOutcome
from codetrials.runtime import CommandResult, CommandRunner
from codetrials.schemas import AgentConfig
from codetrials.schemas.suite import Command


def test_shell_adapter_is_registered() -> None:
    assert "shell" in registered_adapters()


def test_build_agent_uses_registered_factory() -> None:
    config = AgentConfig(name="a", command_template=["echo", "{task_file}"])
    agent = build_agent(config, CommandRunner())
    assert agent.name == "a"


def test_unknown_adapter_raises() -> None:
    config = AgentConfig(name="a", adapter="missing", command_template=["echo", "{task_file}"])
    with pytest.raises(AgentError) as info:
        build_agent(config, CommandRunner())
    assert "registered adapters" in str(info.value)


def test_custom_adapter_round_trip(tmp_path: Path) -> None:
    calls: list[list[str]] = []

    class FakeRunner(CommandRunner):
        def run(
            self,
            command: Command,
            *,
            cwd: Path,
            timeout_seconds: int,
            cancel: Event | None = None,
            pass_env: Iterable[str] = (),
        ) -> CommandResult:
            from codetrials.runtime import normalize_command

            argv = normalize_command(command)
            calls.append(list(argv))
            return CommandResult(argv=argv, exit_code=0, duration_ms=1, stdout="", stderr="")

    class EchoAdapter(BaseAgentAdapter):
        adapter_name = "echo-test"

        def run(self, context: AgentContext) -> AgentOutcome:
            command = self.render_command(context)
            result = self.execute(command, context)
            return self.outcome(result, metadata={"engine": "echo"})

    register_adapter("echo-test", EchoAdapter, replace=True)
    try:
        config = AgentConfig(
            name="echo", adapter="echo-test", command_template=["run", "{task_file}"]
        )
        agent = build_agent(config, FakeRunner())
        outcome = agent.run(
            AgentContext(
                run_id="r1",
                worktree=tmp_path,
                task_file=tmp_path / "task.json",
                prompt_file=tmp_path / "prompt.txt",
                timeout_seconds=10,
            )
        )
        assert calls == [["run", str(tmp_path / "task.json")]]
        assert outcome.metadata["adapter"] == "echo-test"
        assert outcome.metadata["engine"] == "echo"
    finally:
        unregister_adapter("echo-test")


def test_register_duplicate_without_replace_raises() -> None:
    with pytest.raises(ValueError):
        register_adapter("shell", lambda config, runner: build_agent(config, runner))


def test_scaffold_renders_valid_module() -> None:
    source = render_adapter_template("my-agent")
    assert "class MyAgentAdapter(BaseAgentAdapter)" in source
    assert 'register_adapter("my-agent", MyAgentAdapter)' in source
    assert adapter_class_name("my-agent") == "MyAgentAdapter"


def test_scaffold_rejects_bad_name() -> None:
    with pytest.raises(ValueError):
        render_adapter_template("Bad Name!")
