from __future__ import annotations

import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.orchestrator import RunOrchestrator
from codetrials.planner import build_plan
from codetrials.schemas import (
    AgentConfig,
    ExpectationsConfig,
    RepositoryConfig,
    SuiteConfig,
    TaskConfig,
)
from codetrials.trace import summarize_trace, verify_trace
from tests.git_helpers import create_repository

runner = CliRunner()


def _run_once(root: Path, tmp_path: Path) -> Path:
    suite = SuiteConfig(
        version="0.1",
        name="trace-integrity",
        repo=RepositoryConfig(path=str(root)),
        agents=[
            AgentConfig(name="noop", command_template=[sys.executable, "-c", "pass", "{task_file}"])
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
        build_plan(suite, suite_path=tmp_path / "suite.yaml"), suite_name=suite.name
    )
    return Path(result.runs[0].artifact_directory)


def test_summarize_trace_reports_events_and_hash(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    run_dir = _run_once(root, tmp_path)
    summary = summarize_trace(run_dir / "trace.jsonl")
    assert summary.event_count > 0
    assert len(summary.sha256) == 64
    assert summary.first_event_at is not None


def test_verify_trace_passes_for_intact_trace(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    run_dir = _run_once(root, tmp_path)
    verification = verify_trace(run_dir)
    assert verification.ok
    assert verification.computed_sha256 == verification.expected_sha256


def test_verify_trace_detects_tampering(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    run_dir = _run_once(root, tmp_path)
    trace_path = run_dir / "trace.jsonl"
    trace_path.write_text(
        trace_path.read_text(encoding="utf-8") + '{"tampered": true}\n', encoding="utf-8"
    )
    verification = verify_trace(run_dir)
    assert not verification.ok
    assert "modified" in verification.reason or "parse" in verification.reason


def test_trace_verify_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    _run_once(root, tmp_path)
    monkeypatch.chdir(root)
    result = runner.invoke(app, ["trace", "verify", "latest"])
    assert result.exit_code == 0
    assert "OK" in result.stdout
