from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.db import RunRepository
from codetrials.export import export_static_site
from tests.git_helpers import create_repository, git

EXAMPLES = Path(__file__).parent.parent / "examples"
runner = CliRunner()


def test_static_export_is_offline_contained_linked_and_redacted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    shutil.copytree(EXAMPLES, root / "examples")
    git(root, "add", ".")
    git(root, "commit", "-m", "add examples")
    run = runner.invoke(
        app,
        [
            "run",
            str(root / "examples/suites/multi-agent-suite.yaml"),
            "--agent",
            "fake-good",
            "--attempts",
            "2",
        ],
    )
    assert run.exit_code == 0
    history = RunRepository(root)
    suite = history.get_latest_suite_run()
    assert suite is not None
    agent_runs = history.list_agent_runs(suite.id)
    secret = "sk-abcdefghijklmnopqrstuvwxyz123456"
    injected = Path(agent_runs[0].artifact_directory) / "commands/999_injected.stdout.log"
    injected.write_text(f"TOKEN={secret}\n", encoding="utf-8")
    unknown = Path(suite.artifact_directory) / "unknown.bin"
    unknown.write_bytes(secret.encode())
    site = tmp_path / "site"
    monkeypatch.chdir(root)

    exported = runner.invoke(app, ["export", "latest", "--static-site", str(site)])

    assert exported.exit_code == 0
    assert (site / "index.html").is_file()
    assert (site / "suite-report.html").is_file()
    assert (site / "comparison.html").is_file()
    assert (site / "reliability.html").is_file()
    assert (site / "trust.html").is_file()
    for agent in agent_runs:
        agent_root = site / "agent-runs" / agent.run_id
        assert (agent_root / "timeline.html").is_file()
        assert (agent_root / "report.html").is_file()
        assert (agent_root / "diff.patch").is_file()
        timeline = (agent_root / "timeline.html").read_text(encoding="utf-8")
        assert 'href="commands/' in timeline
        assert 'href="diff.patch"' in timeline
        assert 'href="../../index.html"' in timeline
        assert not (agent_root / "prompt.txt").exists()
        assert not (agent_root / "task.json").exists()
    assert not (site / "unknown.bin").exists()
    assert not (site / "codetrials.db").exists()
    assert not (site / "worktrees").exists()
    assert all(
        secret.encode() not in path.read_bytes()
        for path in site.rglob("*")
        if path.is_file()
    )
    copied_injected = (
        site / "agent-runs" / agent_runs[0].run_id / "commands/999_injected.stdout.log"
    )
    assert "[REDACTED:" in copied_injected.read_text(encoding="utf-8")

    refused = runner.invoke(app, ["export", "latest", "--static-site", str(site)])
    assert refused.exit_code == 2
    assert "not empty" in refused.stderr


def test_static_export_rejects_symlinked_known_artifact(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    shutil.copytree(EXAMPLES, root / "examples")
    git(root, "add", ".")
    git(root, "commit", "-m", "add examples")
    run = runner.invoke(
        app,
        [
            "run",
            str(root / "examples/demo-suite.yaml"),
            "--agent",
            "fake-good",
        ],
    )
    assert run.exit_code == 0
    history = RunRepository(root)
    suite = history.get_latest_suite_run()
    assert suite is not None
    agent = history.list_agent_runs(suite.id)[0]
    patch = Path(agent.artifact_directory) / "diff.patch"
    outside = tmp_path / "outside.patch"
    outside.write_text("outside", encoding="utf-8")
    patch.unlink()
    patch.symlink_to(outside)

    with pytest.raises(ValueError, match="symlinked artifact"):
        export_static_site(history, suite.id, tmp_path / "site")
