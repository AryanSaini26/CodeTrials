from __future__ import annotations

from click import unstyle
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.selftest import run_self_test
from codetrials.selftest.checks import (
    check_adapters,
    check_cli_commands,
    check_core_imports,
    check_git_available,
    check_python_version,
    check_schema_version,
)

runner = CliRunner()


def test_individual_checks_pass() -> None:
    assert check_python_version().status == "ok"
    assert check_git_available().status == "ok"
    assert check_core_imports().status == "ok"
    assert check_adapters().status == "ok"
    assert check_schema_version().status == "ok"
    assert check_cli_commands().status == "ok"


def test_run_self_test_is_healthy() -> None:
    report = run_self_test()
    assert report.healthy
    assert report.version
    # Every check returns a known status.
    assert all(r.status in ("ok", "warn", "fail") for r in report.results)


def test_self_test_cli_exits_zero_when_healthy() -> None:
    result = runner.invoke(app, ["self-test"])
    output = unstyle(result.stdout)
    assert result.exit_code == 0
    assert "self-test" in output.lower()
    assert "Healthy" in output


def test_check_results_report_ok_property() -> None:
    report = run_self_test()
    # ok property is True for ok/warn, False only for fail.
    for result in report.results:
        assert result.ok == (result.status != "fail")
