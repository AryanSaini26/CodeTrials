from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.integrations import build_github_comment, write_github_comment
from tests.git_helpers import create_repository
from tests.test_trust import trust_history

runner = CliRunner()


def test_builds_pr_ready_markdown_from_shared_analysis(tmp_path: Path) -> None:
    history = trust_history(tmp_path)

    markdown = build_github_comment(history, "suite-trust")

    assert "## AgentScope / CodeTrials Reliability Report" in markdown
    assert "### Agent comparison" in markdown
    assert "### Reliability" in markdown
    assert "### Trust profiles" in markdown
    assert "### Risk highlights" in markdown
    assert "secret_detected / critical" in markdown
    assert "**bugfix:** good (trusted)" in markdown
    assert "report.html" in markdown
    assert "No GitHub API call was made" in markdown


def test_write_and_cli_refuse_overwrite_without_force(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    trust_history(root)
    destination = root / "comment.md"
    destination.write_text("keep me", encoding="utf-8")

    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        write_github_comment(destination, "replacement")
    assert destination.read_text(encoding="utf-8") == "keep me"

    monkeypatch.chdir(root)
    refused = runner.invoke(
        app, ["github-comment", "latest", "--out", str(destination)]
    )
    exported = runner.invoke(
        app,
        ["github-comment", "latest", "--out", str(destination), "--force"],
    )

    assert refused.exit_code == 2
    assert "refusing to overwrite" in refused.stderr
    assert exported.exit_code == 0
    assert "AgentScope / CodeTrials" in destination.read_text(encoding="utf-8")
