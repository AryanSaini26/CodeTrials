from dataclasses import replace
from pathlib import Path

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

    json_path, html_path = write_suite_reports(result)

    assert json_path.exists()
    assert html_path.exists()
    assert "Best overall" in html_path.read_text(encoding="utf-8")
    assert '"agent_tasks"' in json_path.read_text(encoding="utf-8")
