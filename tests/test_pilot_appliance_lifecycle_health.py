# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""Batch 4: Pilot appliance lifecycle, health, and fresh-clone test."""

from __future__ import annotations

from pathlib import Path

from codetrials.pilot_appliance import health as health_mod
from codetrials.pilot_appliance import lifecycle as lifecycle_mod
from codetrials.pilot_appliance.privacy import assert_pilot_public_artifact, find_raw_pilot_keys

_REPO = Path(__file__).resolve().parents[1]


def test_lifecycle_dry_run_never_executes() -> None:
    for action in ("start", "stop", "reset"):
        result = lifecycle_mod.lifecycle(action)
        assert result["executed"] is False
        assert result["mode"] == "dry_run"
        assert_pilot_public_artifact(result, source="lifecycle.json")


def test_logs_is_plan_only() -> None:
    result = lifecycle_mod.lifecycle("logs", confirm=True)
    assert result["executed"] is False
    assert result["action"] == "logs"


def test_confirm_with_plan_runner_does_not_execute() -> None:
    result = lifecycle_mod.lifecycle("start", confirm=True)
    assert result["executed"] is False
    assert result["mode"] == "confirm"


def test_confirm_with_mock_runner_records_no_process_io() -> None:
    result = lifecycle_mod.lifecycle(
        "start", confirm=True, runner=lifecycle_mod.mock_runner("mock_docker"))
    assert result["executed"] is True
    assert result["runner_category"] == "mock_docker"
    assert find_raw_pilot_keys(result) == []


def test_reset_is_destructive_and_gated() -> None:
    result = lifecycle_mod.lifecycle("reset")
    assert result["destructive"] is True
    assert result["executed"] is False


def test_health_report_source_free() -> None:
    report = health_mod.build_health(_REPO)
    assert report["state"] in ("pilot_ready", "pilot_blocked")
    assert report["blocking_failure_count"] == 0
    assert_pilot_public_artifact(report, source="pilot-health.json")


def test_health_separates_blocking_and_advisory(tmp_path: Path) -> None:
    # An empty repo has no frontend/compose; advisory issues appear but blocking core stays intact.
    report = health_mod.build_health(tmp_path)
    assert report["advisory_issue_count"] >= 1


def test_fresh_clone_test_plan_source_free() -> None:
    plan = health_mod.build_fresh_clone_test(_REPO)
    assert plan["state"] in ("pilot_ready", "pilot_blocked")
    assert plan["required_step_count"] >= 1
    assert_pilot_public_artifact(plan, source="fresh-clone-test.json")
    assert find_raw_pilot_keys(plan) == []


def test_explain_health() -> None:
    assert "Pilot health" in health_mod.explain_health(health_mod.build_health(_REPO))
