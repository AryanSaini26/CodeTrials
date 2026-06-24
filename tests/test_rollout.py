from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.results import Finding, RunStatus
from codetrials.rollout import build_rollout_plan
from tests.test_report import sample_result


def _suite(history: RunRepository) -> None:
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-r", suite_name="Bench", suite_path="suite.yaml", repo_root="/repo",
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
        "suite-r",
        replace(
            base, run_id=f"{agent}-{attempt}", suite_run_id="suite-r", agent_name=agent,
            task_id="t", attempt=attempt, status=status,
            score=replace(base.score, final_score=score), task_tags=tags, findings=findings,
        ),
    )


def test_rollout_plan_classifies_agents(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    _suite(history)
    # A reliably-passing safe agent on "docs".
    for attempt in range(1, 4):
        _insert(history, "claude", attempt, "passed", 95, ("docs",))
    # An agent with critical findings -> blocked under security-sensitive trust.
    for attempt in range(1, 4):
        finding = (
            (Finding("secret_detected", "critical", "x", blocking=True),)
            if attempt == 1
            else ()
        )
        status: RunStatus = "blocked" if attempt == 1 else "passed"
        _insert(history, "risky", attempt, status, 80, ("auth",), findings=finding)

    plan = build_rollout_plan(history, "suite-r")
    # The risky agent (critical finding) is blocked; the safe agent is not.
    assert any("risky for auth" in item for item in plan.block)
    assert not any("claude for docs" in item for item in plan.block)
    assert any("claude for docs" in item for item in (*plan.allow, *plan.review))
    assert plan.standing_rules


def test_rollout_render_includes_standing_rules(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    _suite(history)
    _insert(history, "claude", 1, "passed", 95, ("docs",))
    text = build_rollout_plan(history, "suite-r").render()
    assert "Recommended rollout:" in text
    assert "Standing rules:" in text
    assert "Re-run this benchmark monthly" in text
