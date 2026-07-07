# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 25-27: schedule, intelligence link, and metrics."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.trust.common import find_forbidden_keys
from codetrials.trust.intelligence_link import (
    build_trust_advisories,
    contribution_is_aggregate_only,
    trust_contribution_buckets,
    trust_policy_pack,
)
from codetrials.trust.metrics import build_metrics, render_metrics_html
from codetrials.trust.schedule import (
    CADENCES,
    build_schedule,
    github_actions_workflow,
    is_valid_schedule,
    next_run_plan,
    validate_schedule,
)
from codetrials.trust.store import init_layout, save_latest

# --- schedule ---------------------------------------------------------------

def test_all_cadences_build_and_validate() -> None:
    for cadence in CADENCES:
        schedule = build_schedule(cadence)
        assert is_valid_schedule(schedule)
        assert schedule["cadence"] == cadence


def test_invalid_cadence_rejected() -> None:
    with pytest.raises(ValueError):
        build_schedule("hourly")
    ok, errors = validate_schedule({"kind": "trust_schedule", "cadence": "hourly"})
    assert not ok
    assert errors


def test_next_run_and_workflow() -> None:
    schedule = build_schedule("weekly")
    plan = next_run_plan(schedule)
    assert "trust evidence index" in plan["steps"]
    workflow = github_actions_workflow(schedule)
    assert "codetrials-trust" in workflow
    assert "cron" in workflow


# --- intelligence -----------------------------------------------------------

def test_contribution_is_aggregate_only() -> None:
    evaluation = {"results": [{"status": "satisfied"}, {"status": "missing"}]}
    gaps = {"gaps": [{"gap_category": "missing_dataflow_rule"}]}
    contribution = trust_contribution_buckets(
        evaluation, {"overall_bucket": "medium"}, gaps, {"framework_category": "iso_42001"})
    assert contribution_is_aggregate_only(contribution)
    assert find_forbidden_keys(contribution) == []


def test_advisories_and_pack() -> None:
    contribution = trust_contribution_buckets(
        {}, {}, {"gaps": [{"gap_category": "missing_redteam_validation"}]})
    advisories = build_trust_advisories(contribution)
    assert advisories
    pack = trust_policy_pack(contribution, "trust-policy-2026-07")
    assert pack["advisory_count"] == len(advisories)
    assert pack["aggregate_only"] is True


def test_contribution_excludes_forbidden() -> None:
    evaluation = {"results": [{"status": "satisfied", "password": "hunter2"}]}
    contribution = trust_contribution_buckets(evaluation, {}, {})
    assert "hunter2" not in json.dumps(contribution)


# --- metrics ----------------------------------------------------------------

def test_metrics_local_demo_labeled(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_latest(tmp_path, "evidence-index.json", {"evidence_count": 6, "valid_proofs": 5})
    save_latest(tmp_path, "control-evaluation.json", {
        "control_count": 21, "status_counts": {"satisfied": 15, "missing": 6}})
    metrics = build_metrics(tmp_path)
    assert metrics["mode"] == "local_demo"
    assert metrics["evidence_items_indexed"] == 6
    assert metrics["controls_satisfied"] == 15
    html = render_metrics_html(metrics)
    assert "local demo" in html.lower()
    assert "revenue" not in html.lower()


def test_metrics_counts_exceptions(tmp_path: Path) -> None:
    from codetrials.trust.exceptions import create_exception

    init_layout(tmp_path)
    create_exception(tmp_path, "gap-1", "accepted")
    metrics = build_metrics(tmp_path)
    assert metrics["exceptions_active"] == 1
