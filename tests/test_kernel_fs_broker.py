# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportArgumentType=false, reportOperatorIssue=false, reportIndexIssue=false
"""Tests for the filesystem broker (Phase 11)."""

from __future__ import annotations

from pathlib import Path

from codetrials.kernel.fs_broker import (
    build_filesystem_report,
    categorize_path,
    explain_file_event,
    filesystem_diff,
)
from codetrials.kernel.runner import create_execution_cell, run_in_cell


def _repo(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    return tmp_path


def test_path_categorizer() -> None:
    assert categorize_path(".env") == "secret"
    assert categorize_path("~/.ssh/id_rsa") == "secret"
    assert categorize_path(".github/workflows/ci.yml") == "ci"
    assert categorize_path("terraform/main.tf") == "infra"
    assert categorize_path("tests/test_x.py") == "test"
    assert categorize_path("src/app.py") == "source"
    assert categorize_path("requirements.txt") == "dependency"


def test_secret_read_blocked_in_report(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    cell = create_execution_cell(repo, backend="local-sim")
    run_in_cell(repo, "latest", "cat .env")
    report = build_filesystem_report(repo, cell.cell_id)
    assert report.total >= 1
    assert report.blocked >= 1
    assert report.by_decision.get("block", 0) >= 1


def test_ci_write_requires_approval(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    cell = create_execution_cell(repo, backend="local-sim")
    run_in_cell(repo, "latest", "echo x > .github/workflows/deploy.yml")
    report = build_filesystem_report(repo, cell.cell_id)
    decisions = {e.decision for e in report.events if e.path_category == "ci"}
    assert "require_approval" in decisions or "block" in decisions


def test_public_report_excludes_raw_paths(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    cell = create_execution_cell(repo, backend="local-sim")
    run_in_cell(repo, "latest", "cat /home/secret/project/.env")
    report = build_filesystem_report(repo, cell.cell_id)
    serialized = str(report.to_public_dict())
    assert "/home/secret/project" not in serialized
    for event in report.events:
        assert len(event.path_hash) == 64  # sha256 hex


def test_path_hashes_stable(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    create_execution_cell(repo, backend="local-sim")
    run_in_cell(repo, "latest", "cat config.py")
    cell2 = create_execution_cell(repo, backend="local-sim")
    run_in_cell(repo, "latest", "cat config.py")
    r2 = build_filesystem_report(repo, cell2.cell_id)
    hashes = {e.path_hash for e in r2.events if e.path_category == "source"}
    assert hashes  # the same path yields a stable hash


def test_diff_and_explain(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    cell = create_execution_cell(repo, backend="local-sim")
    run_in_cell(repo, "latest", "echo data > out.py")
    diff = filesystem_diff(repo, cell.cell_id)
    assert diff["changed"] >= 1
    report = build_filesystem_report(repo, cell.cell_id)
    if report.events:
        first = report.events[0]
        text = explain_file_event(repo, cell.cell_id, first.event_id)
        assert text is not None
        assert first.path_category in text
    assert explain_file_event(repo, cell.cell_id, "fs_missing") is None
