from __future__ import annotations

import sys
import zipfile
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.db import RunRepository
from codetrials.evidence import build_evidence, verify_evidence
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


def _run_suite(root: Path) -> str:
    suite = SuiteConfig(
        version="0.1",
        name="evidence",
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
        build_plan(suite, suite_path=root / "suite.yaml"), suite_name=suite.name
    )
    return result.suite_run_id


def test_build_and_verify_evidence(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    suite_run_id = _run_suite(root)
    history = RunRepository(root)

    bundle = build_evidence(history, root, suite_run_id)
    assert (bundle.directory / "manifest.json").is_file()
    assert (bundle.directory / "manifest.sha256").is_file()
    assert (bundle.directory / "artifacts.sha256").is_file()
    assert (bundle.directory / "provenance.json").is_file()
    assert bundle.artifact_count > 0

    verification = verify_evidence(root, suite_run_id)
    assert verification.ok
    assert verification.checked == bundle.artifact_count


def test_verify_detects_tampering(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    suite_run_id = _run_suite(root)
    history = RunRepository(root)
    build_evidence(history, root, suite_run_id)

    # Tamper with a recorded artifact.
    run_dir = next(
        (root / ".codetrials" / "runs" / suite_run_id / "agents").rglob("report.json")
    )
    run_dir.write_text(run_dir.read_text(encoding="utf-8") + "\n# tampered", encoding="utf-8")

    verification = verify_evidence(root, suite_run_id)
    assert not verification.ok
    assert verification.mismatches


def test_export_creates_zip(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    suite_run_id = _run_suite(root)
    history = RunRepository(root)
    from codetrials.evidence import export_evidence

    archive = export_evidence(history, root, suite_run_id, tmp_path / "evidence.zip")
    assert archive.is_file()
    with zipfile.ZipFile(archive) as zf:
        assert "manifest.json" in zf.namelist()


def test_evidence_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    _run_suite(root)
    monkeypatch.chdir(root)
    assert runner.invoke(app, ["evidence", "build", "latest"]).exit_code == 0
    verify = runner.invoke(app, ["evidence", "verify", "latest"])
    assert verify.exit_code == 0
    assert "OK" in verify.stdout
    assert runner.invoke(app, ["provenance", "verify", "latest"]).exit_code == 0


def test_verify_without_bundle_is_friendly(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    suite_run_id = _run_suite(root)
    with pytest.raises(ValueError, match="no evidence bundle"):
        verify_evidence(root, suite_run_id)
