# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 14: GitHub artifacts + schedule."""

from __future__ import annotations

from codetrials.sensor.common import find_forbidden_keys
from codetrials.sensor.github_artifacts import (
    COMMENT_MARKER,
    build_summary,
    render_check_run,
    render_issue_comment,
    render_pr_comment,
)
from codetrials.sensor.schedule import (
    CADENCES,
    build_schedule,
    github_actions_workflow,
    validate_schedule,
)


def test_pass_warn_fail_states() -> None:
    clean = build_summary(event_count=5, rejected=0, store_entries=5,
                          worst_disposition="clean", proof_valid=True)
    assert clean["conclusion"] == "pass"
    warn = build_summary(event_count=5, rejected=0, store_entries=5,
                         worst_disposition="suspicious", proof_valid=True)
    assert warn["conclusion"] == "warn"
    fail = build_summary(event_count=5, rejected=1, store_entries=5,
                         worst_disposition="critical", proof_valid=False)
    assert fail["conclusion"] == "fail"


def test_pr_and_issue_comments_are_source_free() -> None:
    summary = build_summary(event_count=10, rejected=0, store_entries=10,
                            worst_disposition="clean", proof_valid=True)
    pr = render_pr_comment(summary)
    assert COMMENT_MARKER in pr
    assert "Source-free" in pr
    issue = render_issue_comment(summary)
    assert COMMENT_MARKER in issue


def test_check_run_maps_conclusions() -> None:
    summary = build_summary(event_count=1, rejected=0, store_entries=1,
                            worst_disposition="clean", proof_valid=True)
    check = render_check_run(summary)
    assert check["conclusion"] == "success"
    assert find_forbidden_keys(check) == []


def test_schedule_cadences() -> None:
    for cadence in CADENCES:
        config = build_schedule(cadence)
        ok, _ = validate_schedule(config)
        assert ok
        assert find_forbidden_keys(config) == []
    assert build_schedule("yearly")["valid"] is False


def test_schedule_makes_no_background_promise() -> None:
    config = build_schedule("daily")
    assert "does not run this in the background" in str(config["note"])
    workflow = github_actions_workflow("daily")
    assert "cron:" in workflow
    assert "codetrials sensor" in workflow


def test_invalid_schedule() -> None:
    ok, errors = validate_schedule({"cadence": "annually"})
    assert not ok
    assert errors
