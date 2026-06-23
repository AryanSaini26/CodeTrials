from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from tests.git_helpers import create_repository

runner = CliRunner()


def test_init_creates_state_and_policy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    result = runner.invoke(app, ["init"])

    assert result.exit_code == 0
    assert (root / ".codetrials").is_dir()
    policy = root / "codetrials.policy.yaml"
    assert policy.is_file()
    assert "mode: warn" in policy.read_text(encoding="utf-8")


def test_init_is_idempotent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    runner.invoke(app, ["init"])
    (root / "codetrials.policy.yaml").write_text("policy:\n  mode: block\n", encoding="utf-8")

    result = runner.invoke(app, ["init"])

    assert result.exit_code == 0
    # Existing policy is preserved, not overwritten.
    assert "mode: block" in (root / "codetrials.policy.yaml").read_text(encoding="utf-8")


def test_init_outside_git_repo_is_friendly(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["init"])
    assert result.exit_code == 2
    assert "Cannot initialize" in result.stderr


def test_init_github_actions_subcommand_still_works(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    result = runner.invoke(app, ["init", "github-actions"])
    assert result.exit_code == 0
    assert (root / ".github" / "workflows" / "codetrials.yml").is_file()
