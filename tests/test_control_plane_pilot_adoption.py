# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from codetrials.control_plane import (
    adoption_report_markdown,
    compute_adoption,
    compute_pilot_metrics,
    investor_summary_markdown,
    pilot_metrics_markdown,
)
from codetrials.control_plane.enforcement import apply_github_enforcement, plan_github_enforcement
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.results import Finding, RunStatus
from codetrials.runtime import create_runtime_session_record
from codetrials.runtime.proxy import RuntimeProxy
from codetrials.runtime.sources import file_write_source, shell_command_source
from tests.test_report import sample_result


def _seed(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-p", suite_name="Bench", suite_path="s.yaml", repo_root=str(tmp_path),
            base_commit="abc", started_at="s", finished_at="f", status="blocked",
            total_runs=0, passed_runs=0, failed_runs=0, blocked_runs=0, error_runs=0,
            average_score=0, artifact_directory=str(tmp_path / "runs"), report_json_path=None,
            report_html_path=None,
        )
    )
    base = sample_result()
    finding = (Finding("secret_detected", "critical", "x", blocking=True, file_path="a.py"),)
    status: RunStatus = "blocked"
    history.insert_agent_run(
        "suite-p",
        replace(base, run_id="r1", suite_run_id="suite-p", agent_name="claude-code",
                task_id="t", status=status, findings=finding),
    )
    record = create_runtime_session_record(
        agent_name="claude-code", raw_intent="Fix auth", repo_id=str(tmp_path)
    )
    history.insert_runtime_session(record)
    proxy = RuntimeProxy(tmp_path, mode="enforce")
    proxy.preflight(record.id, shell_command_source("rm -rf build"))
    proxy.preflight(record.id, file_write_source("src/auth/session.py"))


def test_pilot_metrics_from_local_data(tmp_path: Path) -> None:
    _seed(tmp_path)
    metrics = compute_pilot_metrics(tmp_path, "demo")
    assert metrics.pilot_id == "demo"
    assert metrics.agents_evaluated >= 1
    assert metrics.runtime_sessions >= 1
    assert metrics.actions_intercepted >= 2
    assert metrics.security_findings_found >= 1
    assert "demo" in pilot_metrics_markdown(metrics)


def test_pilot_metrics_qualitative_override(tmp_path: Path) -> None:
    _seed(tmp_path)
    pilot_dir = tmp_path / ".codetrials" / "pilots" / "acme"
    pilot_dir.mkdir(parents=True)
    (pilot_dir / "metrics.json").write_text(
        json.dumps({"willingness_to_pay": "$1000/mo", "conversion_status": "verbal yes"}),
        encoding="utf-8",
    )
    metrics = compute_pilot_metrics(tmp_path, "acme")
    assert metrics.willingness_to_pay == "$1000/mo"


def test_investor_summary_is_anonymized(tmp_path: Path) -> None:
    _seed(tmp_path)
    summary = investor_summary_markdown(compute_pilot_metrics(tmp_path, "acme"))
    assert "anonymized" in summary.lower()
    assert str(tmp_path) not in summary  # no repo path
    assert "session.py" not in summary


def test_adoption_metrics(tmp_path: Path) -> None:
    _seed(tmp_path)
    apply_github_enforcement(tmp_path, plan_github_enforcement(tmp_path, "o/r", tmp_path / "p"))
    metrics = compute_adoption(tmp_path)
    assert metrics.repos_with_required_check == 1
    assert metrics.prs_checked >= 1
    assert metrics.blocks >= 1
    report = adoption_report_markdown(metrics)
    assert "adoption" in report.lower()


def test_adoption_dashboard_page(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from codetrials.dashboard import create_dashboard

    _seed(tmp_path)
    client = TestClient(create_dashboard(tmp_path))
    response = client.get("/control-plane/adoption")
    assert response.status_code == 200
    assert "adoption" in response.text.lower()