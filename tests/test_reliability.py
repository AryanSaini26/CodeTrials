from dataclasses import replace
from pathlib import Path

from codetrials.analysis import analyze_reliability
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.runtime import CommandResult
from codetrials.verify import VerificationResult
from tests.test_report import sample_result


def test_reliability_detects_flakiness_and_assigns_confidence(tmp_path: Path) -> None:
    history = _reliability_history(tmp_path)

    result = analyze_reliability(history, "suite-reliability")
    profiles = {(item.agent_name, item.task_id): item for item in result.profiles}

    stable = profiles["stable", "fix"]
    assert stable.attempts == 3
    assert stable.pass_count == 3
    assert stable.fail_count == 0
    assert stable.majority_pass
    assert stable.all_pass
    assert stable.mean_score == 91
    assert stable.median_score == 91
    assert stable.score_range == 2
    assert not stable.flaky
    assert stable.verification_instability == ()
    assert stable.confidence == "high"

    flaky = profiles["flaky", "fix"]
    assert flaky.pass_count == 1
    assert flaky.fail_count == 1
    assert flaky.score_range == 40
    assert flaky.verification_instability == ("check",)
    assert flaky.flaky
    assert flaky.confidence == "low"

    medium = profiles["medium", "fix"]
    assert medium.attempts == 2
    assert not medium.flaky
    assert medium.confidence == "medium"
    assert result.flaky_task_count == 1


def _reliability_history(root: Path) -> RunRepository:
    history = RunRepository(root)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-reliability",
            suite_name="Reliability",
            suite_path="suite.yaml",
            repo_root=str(root),
            base_commit="abc",
            started_at="start",
            finished_at="finish",
            status="failed",
            total_runs=7,
            passed_runs=6,
            failed_runs=1,
            blocked_runs=0,
            error_runs=0,
            average_score=85,
            artifact_directory=str(root / ".codetrials/runs/suite-reliability"),
            report_json_path=None,
            report_html_path=None,
        )
    )
    base = sample_result()
    specifications = (
        ("stable", 1, "passed", 90, 100, True),
        ("stable", 2, "passed", 92, 110, True),
        ("stable", 3, "passed", 91, 105, True),
        ("flaky", 1, "passed", 95, 100, True),
        ("flaky", 2, "failed", 55, 300, False),
        ("medium", 1, "passed", 80, 100, True),
        ("medium", 2, "passed", 84, 150, True),
    )
    for agent, attempt, status, score, duration, check_passed in specifications:
        run = replace(
            base,
            run_id=f"run-{agent}-{attempt}",
            suite_run_id="suite-reliability",
            agent_name=agent,
            task_id="fix",
            attempt=attempt,
            status=status,
            duration_ms=duration,
            score=replace(base.score, final_score=score),
            verifications=(_verification(check_passed),),
        )
        history.insert_agent_run("suite-reliability", run)
    return history


def _verification(passed: bool) -> VerificationResult:
    return VerificationResult(
        name="check",
        required=True,
        weight=1,
        command=CommandResult(
            argv=("check",),
            exit_code=0 if passed else 1,
            duration_ms=10,
            stdout="",
            stderr="",
        ),
    )
