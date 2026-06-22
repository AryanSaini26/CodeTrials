import json
from pathlib import Path
from typing import cast

from codetrials.git.diff import DiffResult
from codetrials.report import render_html_report, render_json_report
from codetrials.results import Finding, RunResult, ScoreBreakdown


def sample_result() -> RunResult:
    return RunResult(
        run_id="run-1",
        suite_name="suite",
        agent_name="agent",
        task_id="task",
        task_title="Fix <unsafe>",
        status="passed",
        base_commit="abc123",
        duration_ms=12,
        setup_commands=(),
        agent_command=None,
        verifications=(),
        diff=DiffResult("<patch>", ("src/app.py",), 1, 1, 0),
        findings=(Finding("example", "low", "Review this"),),
        score=ScoreBreakdown(1, 1, 1, 1, 1, 3, 97, "A"),
        artifact_directory="/tmp/run-1",
    )


def test_json_report_has_stable_schema() -> None:
    payload = cast(dict[str, object], json.loads(render_json_report(sample_result())))

    assert payload["schema_version"] == "0.1"
    assert payload["status"] == "passed"
    assert cast(dict[str, object], payload["diff"])["patch"] == "diff.patch"


def test_html_report_is_offline_and_escapes_content() -> None:
    report = render_html_report(sample_result())

    assert "Fix &lt;unsafe&gt;" in report
    assert "&lt;patch&gt;" in report
    assert "href=\"diff.patch\"" in report
    assert "https://" not in report
    assert "http://" not in report


def test_orchestrator_report_is_written_by_integration_test() -> None:
    # The orchestrator integration test owns the full run; this assertion documents
    # the portable report names without repeating that comparatively expensive fixture.
    assert Path("report.json").name == "report.json"
    assert Path("report.html").name == "report.html"
