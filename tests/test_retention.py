from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from codetrials.analytics import compute_org_metrics
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.results import Finding, RunStatus
from codetrials.retention import (
    AlertConfig,
    build_monthly_report,
    evaluate_alerts,
    load_alert_config,
    save_alert_config,
)
from tests.test_report import sample_result


def _history(tmp_path: Path) -> RunRepository:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="s", suite_name="Bench", suite_path="x", repo_root=str(tmp_path),
            base_commit="a", started_at="s", finished_at="f", status="blocked",
            total_runs=2, passed_runs=1, failed_runs=0, blocked_runs=1, error_runs=0,
            average_score=60, artifact_directory=str(tmp_path / "runs"),
            report_json_path=None, report_html_path=None,
        )
    )
    base = sample_result()
    history.insert_agent_run(
        "s",
        replace(base, run_id="claude-1", suite_run_id="s", agent_name="claude",
                task_id="t", status="passed"),
    )
    blocked: RunStatus = "blocked"
    history.insert_agent_run(
        "s",
        replace(base, run_id="risky-1", suite_run_id="s", agent_name="risky", task_id="t",
                status=blocked,
                findings=(Finding("secret_detected", "critical", "x", blocking=True),)),
    )
    return history


def test_alert_config_round_trip(tmp_path: Path) -> None:
    save_alert_config(tmp_path, AlertConfig(security_finding_rate_max=0.1))
    loaded = load_alert_config(tmp_path)
    assert loaded.security_finding_rate_max == 0.1


def test_evaluate_alerts_triggers(tmp_path: Path) -> None:
    metrics = compute_org_metrics(_history(tmp_path))
    # 50% block rate and 50% security rate exceed default thresholds.
    alerts = {a.code for a in evaluate_alerts(metrics, AlertConfig())}
    assert "high-security-finding-rate" in alerts
    assert "high-block-rate" in alerts


def test_no_alerts_when_thresholds_loose(tmp_path: Path) -> None:
    metrics = compute_org_metrics(_history(tmp_path))
    loose = AlertConfig(
        security_finding_rate_max=1.0, policy_block_rate_max=1.0, min_trust_rate=0.0
    )
    assert evaluate_alerts(metrics, loose) == ()


def test_monthly_report(tmp_path: Path) -> None:
    report = build_monthly_report(_history(tmp_path), tmp_path)
    assert "CodeTrials monthly report" in report
    assert "Alerts" in report
    assert "Re-run your benchmark" in report
