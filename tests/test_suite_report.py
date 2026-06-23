from dataclasses import replace
from pathlib import Path

from codetrials.analysis import (
    AgentComparison,
    ComparisonResult,
    ReliabilityProfile,
    ReliabilityResult,
)
from codetrials.report.suite import build_leaderboard, write_suite_reports
from codetrials.results import SuiteRunResult
from tests.test_report import sample_result


def test_leaderboard_ranks_pass_rate_then_score() -> None:
    good = replace(sample_result(), agent_name="good", status="passed")
    bad = replace(sample_result(), agent_name="bad", status="failed")
    leaderboard = build_leaderboard((bad, good))

    assert [item.agent for item in leaderboard] == ["good", "bad"]
    assert leaderboard[0].recommendation == "Best overall"
    assert leaderboard[1].recommendation == "Not recommended"


def test_writes_offline_suite_reports(tmp_path: Path) -> None:
    run = replace(sample_result(), artifact_directory=str(tmp_path / "agent"))
    result = SuiteRunResult(
        suite_run_id="suite-1",
        suite_name="Demo",
        suite_path="suite.yaml",
        repo_root=str(tmp_path),
        base_commit="abc",
        started_at="start",
        finished_at="finish",
        status="passed",
        artifact_directory=str(tmp_path / "suite-1"),
        runs=(run,),
    )

    comparison = ComparisonResult(
        suite_run_id="suite-1",
        suite_name="Demo",
        task_filter=None,
        recommended_agent="agent",
        agents=(
            AgentComparison(
                rank=1,
                agent_name="agent",
                attempts=1,
                passed_attempts=1,
                pass_rate=1,
                mean_score=97,
                median_score=97,
                best_score=97,
                worst_score=97,
                mean_duration_ms=12,
                known_cost_usd=None,
                cost_coverage=0,
                blocking_findings=0,
                secret_findings=0,
                risky_file_changes=0,
                average_files_changed=1,
                average_lines_changed=2,
                average_risk_penalty=3,
                risk_level="medium",
                verdict="Recommended",
            ),
        ),
    )
    reliability = ReliabilityResult(
        suite_run_id="suite-1",
        suite_name="Demo",
        flaky_task_count=0,
        profiles=(
            ReliabilityProfile(
                agent_name="agent",
                task_id="task",
                attempts=3,
                pass_count=3,
                fail_count=0,
                pass_rate=1,
                majority_pass=True,
                all_pass=True,
                mean_score=97,
                median_score=97,
                score_stddev=0,
                min_score=97,
                max_score=97,
                score_range=0,
                mean_duration_ms=12,
                duration_variance=0,
                duration_stddev_ms=0,
                verification_instability=(),
                flaky=False,
                confidence="high",
            ),
        ),
    )

    json_path, html_path = write_suite_reports(
        result,
        comparison=comparison,
        reliability=reliability,
    )

    assert json_path.exists()
    assert html_path.exists()
    assert "Best overall" in html_path.read_text(encoding="utf-8")
    html = html_path.read_text(encoding="utf-8")
    payload = json_path.read_text(encoding="utf-8")
    assert "Agent comparison" in html
    assert "Recommended" in html
    assert "Reliability" in html
    assert "high" in html
    assert '"agent_tasks"' in payload
    assert '"comparison"' in payload
    assert '"reliability"' in payload
