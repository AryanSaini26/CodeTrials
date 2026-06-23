from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import cast

import yaml
from typer.testing import CliRunner

from codetrials.agents import preset_names, render_preset
from codetrials.cli import app
from codetrials.config import load_suite
from codetrials.schemas import SuiteConfig

runner = CliRunner()


def test_every_named_preset_is_valid_editable_yaml() -> None:
    assert preset_names() == ("generic", "codex", "claude", "cursor", "openhands")
    for name in preset_names():
        payload = cast(dict[str, object], yaml.safe_load(render_preset(name)))
        agents = cast(list[dict[str, object]], payload["agents"])
        assert agents[0]["name"] == name
        assert "command_template" in agents[0]

    codex = cast(dict[str, object], yaml.safe_load(render_preset("codex")))
    agent = cast(list[dict[str, object]], codex["agents"])[0]
    command = cast(list[str], agent["command_template"])
    assert "codetrials.agents.stdin_prompt" in command
    assert command[-1] == "-"
    assert "--prompt-file" not in command


def test_all_preset_is_a_complete_valid_suite_and_cli_writes_it(tmp_path: Path) -> None:
    payload = cast(dict[str, object], yaml.safe_load(render_preset("all")))
    suite = SuiteConfig.model_validate(payload)
    assert len(suite.agents) == 5
    destination = tmp_path / "generated" / "suite.yaml"

    result = runner.invoke(app, ["agent", "preset", "all", "--out", str(destination)])

    assert result.exit_code == 0
    assert destination.exists()
    assert len(load_suite(destination).agents) == 5


def test_codex_stdin_wrapper_execs_with_prompt_file_as_stdin(tmp_path: Path) -> None:
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("fix the regression\n", encoding="utf-8")

    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "codetrials.agents.stdin_prompt",
            str(prompt),
            "--",
            sys.executable,
            "-c",
            "import sys; print(sys.stdin.read(), end='')",
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert completed.returncode == 0
    assert completed.stdout == "fix the regression\n"


def test_checked_in_real_agent_template_matches_valid_schema() -> None:
    path = Path(__file__).parent.parent / "examples/suites/real-agents-template.yaml"
    suite = load_suite(path)
    assert [agent.name for agent in suite.agents] == list(preset_names())
