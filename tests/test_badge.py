from __future__ import annotations

from pathlib import Path

from codetrials.badge import build_badge, verify_badge
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord


def _history(tmp_path: Path) -> RunRepository:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-b", suite_name="Bench", suite_path="x", repo_root=str(tmp_path),
            base_commit="a", started_at="s", finished_at="f", status="passed",
            total_runs=1, passed_runs=1, failed_runs=0, blocked_runs=0, error_runs=0,
            average_score=88, artifact_directory=str(tmp_path / "runs"),
            report_json_path=None, report_html_path=None,
        )
    )
    return history


def test_badge_has_markdown_and_svg(tmp_path: Path) -> None:
    badge = build_badge(_history(tmp_path), "suite-b")
    assert "CodeTrials Verified" in badge.markdown
    assert badge.report_id == "suite-b"
    svg = badge.svg()
    assert svg.startswith("<svg")
    assert "passed 88" in svg


def test_verify_badge_round_trip(tmp_path: Path) -> None:
    history = _history(tmp_path)
    badge = build_badge(history, "suite-b")
    assert verify_badge(history, "suite-b", badge.token)
    assert not verify_badge(history, "suite-b", "wrongtoken")


def test_verify_unknown_run(tmp_path: Path) -> None:
    assert not verify_badge(_history(tmp_path), "nope", "x")
