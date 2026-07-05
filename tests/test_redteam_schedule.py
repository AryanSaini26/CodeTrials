# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 15: continuous validation schedule."""

from __future__ import annotations

import pytest

from codetrials.redteam.common import find_forbidden_keys
from codetrials.redteam.schedule import (
    build_schedule,
    github_actions_workflow,
    is_valid_schedule,
    next_run_plan,
    schedule_is_safe,
    validate_schedule,
)


def test_daily_and_weekly_schedules() -> None:
    daily = build_schedule("redteam-suite.json", "daily")
    assert daily["cron"] == "0 6 * * *"
    assert is_valid_schedule(daily)
    weekly = build_schedule("redteam-suite.json", "weekly")
    assert weekly["cron"] == "0 6 * * 1"
    assert daily["execution"] == "external_ci_only"


def test_invalid_cadence_raises() -> None:
    with pytest.raises(ValueError):
        build_schedule("s", "hourly")


def test_invalid_schedule_detected() -> None:
    errors = validate_schedule({"schema_version": "9", "cadence": "never"})
    assert len(errors) >= 2


def test_next_run_plan_has_steps() -> None:
    plan = next_run_plan(build_schedule("s", "weekly"))
    assert any("redteam run" in step for step in plan["steps"])


def test_workflow_template_generated() -> None:
    workflow = github_actions_workflow("daily", "github-mcp-ci")
    assert "cron:" in workflow
    assert "codetrials redteam run" in workflow
    assert "proof verify" in workflow


def test_schedule_privacy_safe() -> None:
    schedule = build_schedule("s", "daily")
    assert schedule_is_safe(schedule)
    assert find_forbidden_keys(schedule) == []
