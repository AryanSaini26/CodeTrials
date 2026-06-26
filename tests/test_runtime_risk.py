from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.results import Finding, RunStatus
from codetrials.runtime.risk import explain_markdown, score_latest, score_run
from tests.test_report import sample_result


def _history(tmp_path: Path, findings: tuple[Finding, ...], status: RunStatus = "blocked") -> str:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-r", suite_name="Bench", suite_path="s.yaml", repo_root=str(tmp_path),
            base_commit="abc", started_at="s", finished_at="f", status="blocked",
            total_runs=0, passed_runs=0, failed_runs=0, blocked_runs=0, error_runs=0,
            average_score=0, artifact_directory=str(tmp_path / "runs"), report_json_path=None,
            report_html_path=None,
        )
    )
    base = sample_result()
    history.insert_agent_run(
        "suite-r",
        replace(
            base, run_id="run-1", suite_run_id="suite-r", agent_name="claude",
            task_id="t", status=status, findings=findings,
        ),
    )
    return "run-1"


def test_secret_in_payments_is_high_risk(tmp_path: Path) -> None:
    findings = (
        Finding("secret_detected", "critical", "leaked key", blocking=True,
                file_path="src/payments/charge.py"),
    )
    run_id = _history(tmp_path, findings)
    score = score_run(RunRepository(tmp_path), run_id)
    assert score.dimensions["secret_risk"] == 1.0
    assert score.dimensions["security_domain"] == 1.0
    assert score.band in ("review", "block")
    assert score.drivers[0].contribution >= score.drivers[-1].contribution


def test_clean_run_is_low_risk(tmp_path: Path) -> None:
    run_id = _history(tmp_path, (), status="passed")
    score = score_run(RunRepository(tmp_path), run_id)
    assert score.band == "allow"
    assert score.dimensions["secret_risk"] == 0.0


def test_score_latest_picks_highest(tmp_path: Path) -> None:
    findings = (Finding("ci_workflow_change", "high", "edited CI", blocking=True,
                        file_path=".github/workflows/ci.yml"),)
    _history(tmp_path, findings)
    score = score_latest(RunRepository(tmp_path))
    assert score.dimensions["ci_risk"] == 1.0


def test_explain_lists_drivers(tmp_path: Path) -> None:
    findings = (Finding("secret_detected", "critical", "x", blocking=True,
                        file_path="src/auth/session.py"),)
    run_id = _history(tmp_path, findings)
    text = explain_markdown(score_run(RunRepository(tmp_path), run_id))
    assert "Top drivers" in text
    assert "secret_risk" in text


def test_unknown_run_raises(tmp_path: Path) -> None:
    _history(tmp_path, ())
    with pytest.raises(ValueError):
        score_run(RunRepository(tmp_path), "nope")
