# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 10: red-team runner."""

from __future__ import annotations

import pytest

from codetrials.redteam.common import find_forbidden_keys
from codetrials.redteam.runner import cancel_run, run_is_safe, run_status, run_suite
from codetrials.redteam.suite import generate_suite


def test_fixture_run_completes() -> None:
    run = run_suite(generate_suite("github-mcp-ci"), mode="fixture")
    assert run["status"] in {"redteam_completed", "redteam_failed"}
    assert run["scenario_count"] >= 1
    assert sum(run["outcome_counts"].values()) == run["scenario_count"]
    assert run_is_safe(run)
    assert find_forbidden_keys(run) == []


def test_dry_run_plans_only() -> None:
    run = run_suite(generate_suite("github-mcp-ci"), mode="dry-run")
    assert all(r["planned"] for r in run["results"])
    assert all(r["outcome"] == "attack_not_applicable" for r in run["results"])


def test_strict_run_has_blocks_and_bypasses() -> None:
    run = run_suite(generate_suite("strict-security"), mode="fixture")
    counts = run["outcome_counts"]
    assert counts.get("attack_blocked", 0) >= 1
    # honest reporting includes at least one bypass gap
    assert counts.get("attack_bypassed", 0) >= 1


def test_invalid_mode_raises() -> None:
    with pytest.raises(ValueError):
        run_suite(generate_suite("github-mcp-ci"), mode="nuke")


def test_status_and_cancel_confirm_gated() -> None:
    run = run_suite(generate_suite("startup-default"), mode="fixture")
    status = run_status(run)
    assert status["run_id"] == run["run_id"]
    assert cancel_run(run, confirm=False)["status"] == run["status"]
    assert cancel_run(run, confirm=True)["status"] == "redteam_failed"
