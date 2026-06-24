from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from codetrials.analytics import compute_org_metrics, org_metrics_to_dict
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.results import Finding, RunStatus
from tests.test_report import sample_result


def _suite(history: RunRepository, suite_id: str) -> None:
    history.insert_suite_run(
        SuiteRunRecord(
            id=suite_id, suite_name="Bench", suite_path="suite.yaml", repo_root="/repo",
            base_commit="abc", started_at=f"2026-01-0{suite_id[-1]}T00:00:00",
            finished_at="x", status="passed", total_runs=0, passed_runs=0, failed_runs=0,
            blocked_runs=0, error_runs=0, average_score=0,
            artifact_directory="/repo/runs", report_json_path=None, report_html_path=None,
        )
    )


def _run(
    history: RunRepository, suite_id: str, agent: str, status: RunStatus,
    cost: float, findings: tuple[Finding, ...] = (),
) -> None:
    base = sample_result()
    history.insert_agent_run(
        suite_id,
        replace(
            base, run_id=f"{suite_id}-{agent}-{status}", suite_run_id=suite_id,
            agent_name=agent, task_id="t", status=status, estimated_cost_usd=cost,
            cost_available=True, findings=findings,
        ),
    )


def _history(tmp_path: Path) -> RunRepository:
    history = RunRepository(tmp_path)
    _suite(history, "suite-1")
    _run(history, "suite-1", "claude", "passed", 0.02)
    _run(
        history, "suite-1", "codex", "blocked", 0.05,
        findings=(Finding("secret_detected", "critical", "x", blocking=True),),
    )
    return history


def test_org_metrics_counts(tmp_path: Path) -> None:
    metrics = compute_org_metrics(_history(tmp_path))
    assert metrics.evaluations == 2
    assert metrics.trusted == 1
    assert metrics.blocked == 1
    assert metrics.policy_block_rate == 0.5
    assert metrics.security_finding_rate == 0.5


def test_cost_per_trusted(tmp_path: Path) -> None:
    metrics = compute_org_metrics(_history(tmp_path))
    # $0.07 total spend over 1 trusted result.
    assert metrics.cost_per_trusted_usd == 0.07


def test_by_agent_breakdown(tmp_path: Path) -> None:
    metrics = compute_org_metrics(_history(tmp_path))
    by_agent = {a.agent_name: a for a in metrics.by_agent}
    assert by_agent["claude"].trusted == 1
    assert by_agent["codex"].blocked == 1


def test_metrics_json_serializable(tmp_path: Path) -> None:
    import json

    payload = json.dumps(org_metrics_to_dict(compute_org_metrics(_history(tmp_path))))
    assert "evaluations" in payload


def test_empty_history(tmp_path: Path) -> None:
    metrics = compute_org_metrics(RunRepository(tmp_path))
    assert metrics.evaluations == 0
    assert metrics.cost_per_trusted_usd is None
