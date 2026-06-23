from __future__ import annotations

from dataclasses import replace

from codetrials.analysis import ComparisonResult
from codetrials.analysis.compare import AgentComparison
from codetrials.report.manager_summary import build_manager_summary
from codetrials.results import SuiteRunResult
from tests.test_report import sample_result


def _suite(*statuses: str) -> SuiteRunResult:
    base = sample_result()
    runs = tuple(
        replace(base, run_id=f"r{i}", status=status)  # type: ignore[arg-type]
        for i, status in enumerate(statuses)
    )
    return SuiteRunResult(
        suite_run_id="s",
        suite_name="Demo",
        suite_path="suite.yaml",
        repo_root="/repo",
        base_commit="abc",
        started_at="start",
        finished_at="finish",
        status="passed",
        artifact_directory="/repo/.codetrials/runs/s",
        runs=runs,
    )


def _comparison(recommended: str | None) -> ComparisonResult:
    agent = AgentComparison(
        rank=1,
        agent_name="codex",
        attempts=3,
        passed_attempts=2,
        pass_rate=0.8,
        mean_score=87.0,
        median_score=88.0,
        best_score=90.0,
        worst_score=80.0,
        mean_duration_ms=1000.0,
        known_cost_usd=None,
        cost_coverage=0.0,
        blocking_findings=0,
        secret_findings=0,
        risky_file_changes=0,
        average_files_changed=1.0,
        average_lines_changed=5.0,
        average_risk_penalty=2.0,
        risk_level="low",
        verdict="Best bug-fix agent",
    )
    return ComparisonResult(
        suite_run_id="s",
        suite_name="Demo",
        task_filter=None,
        agents=(agent,),
        recommended_agent=recommended,
    )


def test_summary_headline_names_best_agent() -> None:
    summary = build_manager_summary(_suite("passed", "failed"), _comparison("codex"), None, None)
    assert "codex" in summary.headline
    assert any("passed" in finding for finding in summary.key_findings)
    assert summary.next_actions


def test_summary_handles_no_recommendation() -> None:
    summary = build_manager_summary(_suite("blocked"), _comparison(None), None, None)
    assert "No agent" in summary.headline
    assert summary.next_actions


def test_summary_without_analysis() -> None:
    summary = build_manager_summary(_suite("passed"), None, None, None)
    assert summary.headline
    assert summary.key_findings
