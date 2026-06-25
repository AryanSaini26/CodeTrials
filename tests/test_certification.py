from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from codetrials.certification import (
    build_certification,
    certified_agents,
    render_certification_html,
)
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.results import Finding, RunStatus
from tests.test_report import sample_result


def _suite(history: RunRepository) -> None:
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-c", suite_name="Bench", suite_path="suite.yaml", repo_root="/repo",
            base_commit="abc", started_at="s", finished_at="f", status="passed",
            total_runs=0, passed_runs=0, failed_runs=0, blocked_runs=0, error_runs=0,
            average_score=0, artifact_directory="/repo/runs", report_json_path=None,
            report_html_path=None,
        )
    )


def _insert(
    history: RunRepository, agent: str, attempt: int, status: RunStatus, score: float,
    tags: tuple[str, ...], findings: tuple[Finding, ...] = (),
) -> None:
    base = sample_result()
    history.insert_agent_run(
        "suite-c",
        replace(
            base, run_id=f"{agent}-{attempt}", suite_run_id="suite-c", agent_name=agent,
            task_id="t", attempt=attempt, status=status,
            score=replace(base.score, final_score=score, risk_penalty=0), task_tags=tags,
            findings=findings,
        ),
    )


def _history(tmp_path: Path) -> RunRepository:
    history = RunRepository(tmp_path)
    _suite(history)
    for attempt in range(1, 4):
        _insert(history, "claude", attempt, "passed", 95, ("docs",))
    for attempt in range(1, 4):
        finding = (
            (Finding("secret_detected", "critical", "x", blocking=True),) if attempt == 1 else ()
        )
        status: RunStatus = "blocked" if attempt == 1 else "passed"
        _insert(history, "risky", attempt, status, 80, ("auth",), findings=finding)
    return history


def test_certified_agents(tmp_path: Path) -> None:
    assert set(certified_agents(_history(tmp_path), "suite-c")) == {"claude", "risky"}


def test_risky_agent_gets_f(tmp_path: Path) -> None:
    cert = build_certification(_history(tmp_path), "suite-c", "risky")
    assert cert.grade == "F"
    assert "auth" in cert.blocked_use


def test_safe_agent_is_not_blocked(tmp_path: Path) -> None:
    cert = build_certification(_history(tmp_path), "suite-c", "claude")
    assert cert.grade in ("A", "B", "C", "D")
    assert "docs" not in cert.blocked_use


def test_render_html(tmp_path: Path) -> None:
    cert = build_certification(_history(tmp_path), "suite-c", "claude")
    html = render_certification_html(cert)
    assert "AI Agent Risk Certification" in html
    assert cert.grade in html
    assert "Limitations" in html


def test_unknown_agent_raises(tmp_path: Path) -> None:
    import pytest

    with pytest.raises(ValueError):
        build_certification(_history(tmp_path), "suite-c", "nobody")
