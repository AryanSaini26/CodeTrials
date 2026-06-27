from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.dev_ux import export_vscode_extension, install_precommit_hook, run_precommit
from codetrials.git.repo import run_git
from tests.git_helpers import create_repository

runner = CliRunner()


def test_precommit_install_and_run_no_changes(tmp_path: Path) -> None:
    repo = create_repository(tmp_path / "repo")

    hook = install_precommit_hook(repo)
    result = run_precommit(repo)

    assert hook.is_file()
    assert "codetrials precommit run" in hook.read_text(encoding="utf-8")
    assert result.passed
    assert result.message == "No staged changes."


def test_precommit_blocks_staged_risky_diff(tmp_path: Path) -> None:
    repo = create_repository(tmp_path / "repo")
    (repo / "app.py").write_text("eval(user_input)\n", encoding="utf-8")
    run_git(repo, "add", "app.py")

    result = run_precommit(repo)

    assert not result.passed
    assert result.report is not None
    assert result.report.verdict == "block"


def test_precommit_and_ide_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = create_repository(tmp_path / "repo")
    monkeypatch.chdir(repo)
    out = repo / "integrations" / "vscode"

    install = runner.invoke(app, ["precommit", "install"])
    clean = runner.invoke(app, ["precommit", "run"])
    exported = runner.invoke(app, ["ide", "export-vscode", "--out", str(out)])

    assert install.exit_code == 0
    assert clean.exit_code == 0
    assert exported.exit_code == 0
    assert (out / "package.json").is_file()
    assert (out / "src" / "extension.js").is_file()


def test_export_vscode_extension(tmp_path: Path) -> None:
    written = export_vscode_extension(tmp_path / "vscode")

    assert len(written) == 3
    assert (tmp_path / "vscode" / "README.md").is_file()
