import sys
from pathlib import Path

import pytest
import yaml
from click import unstyle
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from tests.git_helpers import create_repository, git

FIXTURES = Path(__file__).parent / "fixtures"
runner = CliRunner()


def test_help_lists_validate_command() -> None:
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "validate" in result.stdout

    run_help = runner.invoke(app, ["run", "--help"])
    assert run_help.exit_code == 0
    help_text = unstyle(run_help.stdout)
    assert "--trace" in help_text
    assert "--no-trace" in help_text


def test_validate_accepts_valid_suite() -> None:
    result = runner.invoke(app, ["validate", str(FIXTURES / "valid-suite.yaml")])

    assert result.exit_code == 0
    assert "Suite is valid" in result.stdout
    assert "validation-fixture" in result.stdout


def test_validate_rejects_invalid_suite(tmp_path: Path) -> None:
    suite_path = tmp_path / "invalid.yaml"
    suite_path.write_text("version: '0.1'\nname: broken\n", encoding="utf-8")

    result = runner.invoke(app, ["validate", str(suite_path)])

    assert result.exit_code == 2
    assert "Invalid suite" in result.stderr


def test_run_executes_suite_and_prints_report(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    (root / "agent.py").write_text(
        "from pathlib import Path\nPath('tracked.txt').write_text('fixed\\n')\n",
        encoding="utf-8",
    )
    git(root, "add", ".")
    git(root, "commit", "-m", "agent")
    suite_path = tmp_path / "suite.yaml"
    suite_path.write_text(
        yaml.safe_dump(
            {
                "version": "0.1",
                "name": "cli-integration",
                "repo": {"path": str(root)},
                "agents": [
                    {
                        "name": "good",
                        "command_template": [sys.executable, "agent.py", "{task_file}"],
                    }
                ],
                "tasks": [
                    {
                        "id": "fix",
                        "title": "Fix file",
                        "prompt": "Fix it",
                        "verify": [
                            {
                                "name": "check",
                                "command": [
                                    sys.executable,
                                    "-c",
                                    "from pathlib import Path; "
                                    "assert Path('tracked.txt').read_text() == 'fixed\\n'",
                                ],
                            }
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    result = runner.invoke(app, ["run", str(suite_path)])

    assert result.exit_code == 0
    assert "cli-integration" in result.stdout
    assert "passed" in result.stdout
    assert any(root.glob(".codetrials/runs/*/agents/*/*/attempt-*/report.html"))
    assert any(root.glob(".codetrials/runs/*/agents/*/*/attempt-*/trace.jsonl"))


def test_list_and_show_read_sqlite_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    history = RunRepository(root)
    record = SuiteRunRecord(
        id="suite-demo",
        suite_name="Demo",
        suite_path="suite.yaml",
        repo_root=str(root),
        base_commit="abc",
        started_at="2026-01-01T00:00:00+00:00",
        finished_at="2026-01-01T00:01:00+00:00",
        status="passed",
        total_runs=2,
        passed_runs=2,
        failed_runs=0,
        blocked_runs=0,
        error_runs=0,
        average_score=95,
        artifact_directory=str(root / ".codetrials/runs/suite-demo"),
        report_json_path="suite-report.json",
        report_html_path="suite-report.html",
    )
    history.insert_suite_run(record)
    monkeypatch.chdir(root)

    listed = runner.invoke(app, ["list", "runs"])
    shown = runner.invoke(app, ["show", "latest"])

    assert listed.exit_code == 0
    assert "suite-demo" in listed.stdout
    assert shown.exit_code == 0
    assert "Average score: 95.00" in shown.stdout
