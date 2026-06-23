from __future__ import annotations

import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.db import RunRepository
from codetrials.orchestrator import RunOrchestrator
from codetrials.planner import build_plan
from codetrials.schemas import (
    AgentConfig,
    ExpectationsConfig,
    RepositoryConfig,
    SuiteConfig,
    TaskConfig,
)
from tests.git_helpers import create_repository

runner = CliRunner()

_SUITE_YAML = """version: "0.1"
name: rerun-suite
repo:
  path: .
agents:
  - name: noop
    command_template: [{python}, "-c", "pass", "{{task_file}}"]
  - name: other
    command_template: [{python}, "-c", "pass", "{{task_file}}"]
tasks:
  - id: t
    title: T
    prompt: noop
    expectations:
      require_diff: false
"""


def _seed(root: Path) -> str:
    suite_path = root / "suite.yaml"
    suite_path.write_text(_SUITE_YAML.format(python=sys.executable), encoding="utf-8")
    suite = SuiteConfig(
        version="0.1",
        name="rerun-suite",
        repo=RepositoryConfig(path=str(root)),
        agents=[
            AgentConfig(
                name="noop",
                command_template=[sys.executable, "-c", "pass", "{task_file}"],
            ),
            AgentConfig(
                name="other",
                command_template=[sys.executable, "-c", "pass", "{task_file}"],
            ),
        ],
        tasks=[
            TaskConfig(
                id="t",
                title="T",
                prompt="noop",
                expectations=ExpectationsConfig(require_diff=False),
            )
        ],
    )
    result = RunOrchestrator().execute(
        build_plan(suite, suite_path=suite_path),
        suite_name=suite.name,
        suite_path=suite_path,
        allow_dirty=True,
    )
    return result.runs[0].run_id


def test_rerun_reuses_task_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    original = _seed(root)
    monkeypatch.chdir(root)

    result = runner.invoke(app, ["rerun", original, "--allow-dirty"])
    assert result.exit_code == 0, result.output
    assert "New run:" in result.stdout
    runs = RunRepository(root).list_suite_runs(10)
    # Original suite run plus the rerun suite run.
    assert len(runs) >= 2


def test_rerun_with_different_agent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    original = _seed(root)
    monkeypatch.chdir(root)

    result = runner.invoke(app, ["rerun", original, "--agent", "other", "--allow-dirty"])
    assert result.exit_code == 0, result.output
    assert "with other" in result.stdout


def test_rerun_unknown_run_is_friendly(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    result = runner.invoke(app, ["rerun", "nope"])
    assert result.exit_code == 2
    assert "Cannot rerun" in result.stderr


def test_replay_prints_timeline(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    _seed(root)
    monkeypatch.chdir(root)
    result = runner.invoke(app, ["replay", "latest"])
    assert result.exit_code == 0
    assert "Replay" in result.stdout
