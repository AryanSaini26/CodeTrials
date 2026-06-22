from __future__ import annotations

import sys
from pathlib import Path

from codetrials.agents import AgentContext, AgentRegistry
from codetrials.schemas import AgentConfig


def test_shell_agent_renders_file_placeholders(tmp_path: Path) -> None:
    task_file = tmp_path / "task.json"
    prompt_file = tmp_path / "prompt.txt"
    task_file.write_text("{}", encoding="utf-8")
    prompt_file.write_text("hello agent", encoding="utf-8")
    config = AgentConfig(
        name="fake",
        command_template=[
            sys.executable,
            "-c",
            "import pathlib,sys; print(pathlib.Path(sys.argv[1]).read_text())",
            "{prompt_file}",
        ],
    )
    agent = AgentRegistry().create(config)

    outcome = agent.run(
        AgentContext(
            run_id="run-1",
            worktree=tmp_path,
            task_file=task_file,
            prompt_file=prompt_file,
            timeout_seconds=5,
        )
    )

    assert outcome.command.succeeded
    assert outcome.command.stdout == "hello agent\n"
    assert outcome.metadata["adapter"] == "shell"

