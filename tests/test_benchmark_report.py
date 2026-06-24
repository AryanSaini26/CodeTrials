from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from codetrials.benchmark import build_benchmark_report, render_markdown, report_to_dict
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.results import RunStatus
from tests.test_report import sample_result


def _history(tmp_path: Path) -> RunRepository:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-bench",
            suite_name="Bench",
            suite_path="suite.yaml",
            repo_root=str(tmp_path),
            base_commit="abc",
            started_at="2026-01-01T00:00:00",
            finished_at="2026-01-01T01:00:00",
            status="passed",
            total_runs=4,
            passed_runs=3,
            failed_runs=1,
            blocked_runs=0,
            error_runs=0,
            average_score=82,
            artifact_directory=str(tmp_path / "runs"),
            report_json_path=None,
            report_html_path=None,
        )
    )

    def _run(agent: str, attempt: int, status: RunStatus, score: float, cost: float) -> None:
        base = sample_result()
        history.insert_agent_run(
            "suite-bench",
            replace(
                base,
                run_id=f"{agent}-{attempt}",
                suite_run_id="suite-bench",
                agent_name=agent,
                task_id="fix",
                attempt=attempt,
                status=status,
                score=replace(base.score, final_score=score),
                estimated_cost_usd=cost,
                cost_available=True,
                task_tags=("bugfix",),
            ),
        )

    _run("fast", 1, "passed", 88, 0.01)
    _run("fast", 2, "passed", 86, 0.01)
    _run("slow", 1, "passed", 70, 0.10)
    _run("slow", 2, "failed", 40, 0.10)
    return history


def test_build_benchmark_report_combines_surfaces(tmp_path: Path) -> None:
    report = build_benchmark_report(_history(tmp_path), "suite-bench")
    assert report.suite_name == "Bench"
    assert report.total_runs == 4
    assert report.total_cost_usd is not None
    agents = {row.agent_name: row for row in report.agents}
    assert "fast" in agents
    assert agents["fast"].trust_score is not None
    assert agents["fast"].cost_per_pass_usd is not None
    assert report.recommended_agent is not None


def test_render_markdown_has_leaderboard(tmp_path: Path) -> None:
    report = build_benchmark_report(_history(tmp_path), "suite-bench")
    markdown = render_markdown(report)
    assert "# Benchmark report — Bench" in markdown
    assert "## Leaderboard" in markdown
    assert "fast" in markdown


def test_report_to_dict_is_json_safe(tmp_path: Path) -> None:
    import json

    report = build_benchmark_report(_history(tmp_path), "suite-bench")
    payload = json.dumps(report_to_dict(report))
    assert "Bench" in payload
