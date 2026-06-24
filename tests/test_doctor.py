from __future__ import annotations

from pathlib import Path

from click import unstyle
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.selftest import run_doctor

runner = CliRunner()


def test_run_doctor_includes_environment_checks(tmp_path: Path) -> None:
    report = run_doctor(tmp_path)
    names = {result.name for result in report.results}
    # Core self-test checks plus environment diagnostics.
    assert {"python", "git", "imports", "adapters"} <= names
    assert {"docker", "github-token", "example-suite"} <= names
    assert all(r.status in ("ok", "warn", "fail") for r in report.results)


def test_doctor_healthy_without_failures(tmp_path: Path) -> None:
    report = run_doctor(tmp_path)
    # Missing Docker/token are warnings, never failures.
    assert report.healthy


def test_doctor_cli_runs() -> None:
    result = runner.invoke(app, ["doctor"])
    output = unstyle(result.stdout)
    assert result.exit_code == 0
    assert "doctor" in output.lower()
