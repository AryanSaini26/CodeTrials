from dataclasses import replace
from pathlib import Path

import pytest
from click import unstyle
from typer.testing import CliRunner

from codetrials.analysis import analyze_trust
from codetrials.cli import app
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.results import Finding, RunResult, RunStatus
from tests.git_helpers import create_repository
from tests.test_report import sample_result

runner = CliRunner()


def test_trust_profiles_apply_thresholds_and_recommend_by_tag(tmp_path: Path) -> None:
    history = trust_history(tmp_path)

    trust = analyze_trust(history, "suite-trust")
    profiles = {(item.agent_name, item.tag): item for item in trust.profiles}

    good = profiles["good", "bugfix"]
    assert good.pass_rate == 1
    assert good.mean_score == 88
    assert good.verdict == "trusted"
    assert good.confidence == "high"

    unsafe = profiles["unsafe", "bugfix"]
    assert unsafe.pass_rate == 0.8
    assert unsafe.critical_finding_frequency == 0.2
    assert unsafe.verdict == "blocked"

    review = profiles["review", "bugfix"]
    assert round(review.pass_rate, 3) == 0.667
    assert review.verdict == "needs_review"

    untagged = profiles["untagged-agent", "untagged"]
    assert untagged.verdict == "trusted"
    recommendations = {item.tag: item for item in trust.recommendations}
    assert recommendations["bugfix"].agent_name == "good"
    assert recommendations["bugfix"].verdict == "trusted"
    assert recommendations["untagged"].agent_name == "untagged-agent"


def test_trust_dimensions_are_decomposed(tmp_path: Path) -> None:
    history = trust_history(tmp_path)
    trust = analyze_trust(history, "suite-trust")
    good = {(item.agent_name, item.tag): item for item in trust.profiles}["good", "bugfix"]
    assert 0 <= good.dimensions.correctness <= 100
    assert good.dimensions.reliability == 100  # high confidence
    assert good.dimensions.safety == 100  # no risk, no critical findings
    assert good.trust_score == good.dimensions.overall
    assert good.reasons


def test_security_sensitive_blocks_on_any_critical(tmp_path: Path) -> None:
    history = trust_history(tmp_path)
    strict = analyze_trust(history, "suite-trust", security_sensitive=True)
    profiles = {(item.agent_name, item.tag): item for item in strict.profiles}
    # The unsafe agent has critical findings -> always blocked under strict mode.
    assert profiles["unsafe", "bugfix"].verdict == "blocked"
    assert strict.security_sensitive is True


def test_trust_explain_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    trust_history(root)
    monkeypatch.chdir(root)
    result = runner.invoke(app, ["trust-explain", "latest"])
    output = unstyle(result.stdout)
    assert result.exit_code == 0
    assert "Trust breakdown" in output
    assert "pass rate" in output  # reason lines printed below the table


def test_trust_cli_supports_latest_and_agent_filter(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    trust_history(root)
    monkeypatch.chdir(root)

    result = runner.invoke(app, ["trust-profiles", "latest", "--agent", "good"])
    output = unstyle(result.stdout)

    assert result.exit_code == 0
    assert "Agent trust" in output
    assert "good" in output
    assert "unsafe" not in output
    assert "Recommended agent by task type" in output


def trust_history(root: Path) -> RunRepository:
    history = RunRepository(root)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-trust",
            suite_name="Trust",
            suite_path="suite.yaml",
            repo_root=str(root),
            base_commit="abc",
            started_at="start",
            finished_at="finish",
            status="blocked",
            total_runs=14,
            passed_runs=12,
            failed_runs=1,
            blocked_runs=1,
            error_runs=0,
            average_score=84,
            artifact_directory=str(root / ".codetrials/runs/suite-trust"),
            report_json_path=None,
            report_html_path=None,
        )
    )
    base = sample_result()
    for attempt in range(1, 6):
        _insert(history, base, "good", attempt, "passed", 88, ("bugfix",))
    for attempt in range(1, 6):
        status: RunStatus = "blocked" if attempt == 1 else "passed"
        finding = (
            Finding("secret_detected", "critical", "Redacted.", blocking=True),
        ) if attempt == 1 else ()
        _insert(
            history,
            base,
            "unsafe",
            attempt,
            status,
            86,
            ("bugfix",),
            findings=finding,
        )
    review_statuses: tuple[RunStatus, ...] = ("passed", "passed", "failed")
    for attempt, status in enumerate(review_statuses, start=1):
        _insert(history, base, "review", attempt, status, 75, ("bugfix",))
    _insert(history, base, "untagged-agent", 1, "passed", 90, ())
    return history


def _insert(
    history: RunRepository,
    base: RunResult,
    agent: str,
    attempt: int,
    status: RunStatus,
    score: float,
    tags: tuple[str, ...],
    *,
    findings: tuple[Finding, ...] = (),
) -> None:
    result = replace(
        base,
        run_id=f"run-{agent}-{attempt}",
        suite_run_id="suite-trust",
        agent_name=agent,
        task_id="fix",
        attempt=attempt,
        status=status,
        findings=findings,
        score=replace(base.score, final_score=score, risk_penalty=5 if agent == "unsafe" else 0),
        task_tags=tags,
    )
    history.insert_agent_run("suite-trust", result)
