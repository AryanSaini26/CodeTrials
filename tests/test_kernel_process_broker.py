"""Tests for the process and command broker (Phase 14)."""

from __future__ import annotations

from pathlib import Path

from codetrials.kernel.process_broker import (
    build_process_report,
    classify_command,
    explain_process,
    load_commands,
    process_tree,
)
from codetrials.kernel.runner import create_execution_cell, run_in_cell


def _repo(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    return tmp_path


def test_command_classification() -> None:
    assert classify_command("python -m pytest") == "test_runner"
    assert classify_command("ruff check .") == "linter"
    assert classify_command("curl http://x") == "network_tool"
    assert classify_command("pip install requests") == "package_install"
    assert classify_command("git status") == "git_command"


def test_test_runner_allowed(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    cell = create_execution_cell(repo, backend="local-sim")
    run_in_cell(repo, "latest", "python -m pytest")
    commands = load_commands(repo, cell.cell_id)
    assert commands
    assert commands[-1].category == "test_runner"
    assert commands[-1].decision == "allow"


def test_network_tools_blocked(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    cell = create_execution_cell(repo, backend="local-sim")
    for cmd in ("curl http://x", "wget http://x", "ssh host", "scp a b"):
        run_in_cell(repo, "latest", cmd)
    commands = load_commands(repo, cell.cell_id)
    blocked = [c for c in commands if c.decision == "block"]
    assert len(blocked) >= 4


def test_install_approval_gated(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    cell = create_execution_cell(repo, backend="local-sim")
    run_in_cell(repo, "latest", "pip install requests")
    commands = load_commands(repo, cell.cell_id)
    assert commands[-1].decision == "require_approval"


def test_process_report_and_tree(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    cell = create_execution_cell(repo, backend="local-sim")
    run_in_cell(repo, "latest", "python -m pytest")
    report = build_process_report(repo, cell.cell_id)
    assert report.total >= 1
    tree = process_tree(repo, cell.cell_id)
    assert "roots" in tree
    assert tree["nodes"]


def test_explain_process(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    cell = create_execution_cell(repo, backend="local-sim")
    run_in_cell(repo, "latest", "python -m pytest")
    report = build_process_report(repo, cell.cell_id)
    proc = report.processes[0]
    text = explain_process(repo, cell.cell_id, proc.process_id)
    assert text is not None
    assert proc.category in text
    assert explain_process(repo, cell.cell_id, "proc_missing") is None


def test_public_report_excludes_raw_command(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    cell = create_execution_cell(repo, backend="local-sim")
    run_in_cell(repo, "latest", "python -m pytest tests/test_secret_thing.py")
    report = build_process_report(repo, cell.cell_id)
    assert "test_secret_thing" not in str(report.to_public_dict())
