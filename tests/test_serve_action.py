from __future__ import annotations

from pathlib import Path

import yaml
from typer.testing import CliRunner

from codetrials.cli import app

runner = CliRunner()

_ACTION = Path(__file__).resolve().parents[1] / "action" / "action.yml"


def test_serve_missing_directory_is_friendly(tmp_path: Path) -> None:
    result = runner.invoke(app, ["serve", "--report-dir", str(tmp_path / "missing")])
    assert result.exit_code == 2
    assert "Cannot serve reports" in result.stderr


def test_action_yaml_is_valid() -> None:
    data = yaml.safe_load(_ACTION.read_text(encoding="utf-8"))
    assert data["runs"]["using"] == "composite"
    assert "suite" in data["inputs"]
    steps = data["runs"]["steps"]
    commands = " ".join(str(step.get("run", "")) for step in steps)
    assert "codetrials run" in commands
    assert "codetrials policy check" in commands
    assert "codetrials github-comment" in commands
