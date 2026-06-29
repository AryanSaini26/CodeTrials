# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportArgumentType=false, reportOperatorIssue=false, reportIndexIssue=false
"""Tests for resource governance (Phase 16)."""

from __future__ import annotations

from pathlib import Path

from codetrials.kernel.policy import compile_policy
from codetrials.kernel.resources import (
    build_resource_report,
    check_limits,
    explain_resource_report,
)
from codetrials.kernel.runner import create_execution_cell, run_in_cell


def _repo(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    return tmp_path


def test_timeout_limit_detected(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path, "security-sensitive")
    usage = {"wall_time_seconds": policy.resources.wall_time_seconds + 100}
    assert "wall_time_seconds" in check_limits(usage, policy)


def test_output_cap_detected(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path, "security-sensitive")
    usage = {"output_mb": policy.resources.max_output_mb + 50}
    assert "max_output_mb" in check_limits(usage, policy)


def test_within_limits_no_hits(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path, "open-source")
    usage = {"cpu_seconds": 1, "wall_time_seconds": 1, "memory_mb": 8, "max_processes": 1,
             "output_mb": 0}
    assert check_limits(usage, policy) == []


def test_report_built_from_run(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    cell = create_execution_cell(repo, backend="local-sim")
    run_in_cell(repo, "latest", "python -m pytest")
    policy = compile_policy(repo)
    report = build_resource_report(repo, cell.cell_id, policy)
    assert report.cell_id == cell.cell_id
    assert "cpu_seconds" in report.limits
    text = explain_resource_report(report)
    assert "Resource report" in text


def test_process_count_cap(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path, "security-sensitive")
    usage = {"max_processes": policy.resources.max_processes + 1}
    assert "max_processes" in check_limits(usage, policy)
