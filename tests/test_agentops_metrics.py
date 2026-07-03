# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportOptionalSubscript=false
"""Tests for AgentOps metrics (Phase 20)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.agentops.metrics import METRICS, compute_metrics, metrics_report_html
from codetrials.agentops.store import init_layout, save_latest, save_record


def _seed(repo_root: Path) -> None:
    init_layout(repo_root)
    save_latest(repo_root, "tasks.json", {"tasks": [{"task_id": "a"}, {"task_id": "b"}]})
    save_latest(repo_root, "classified-tasks.json", {"tasks": [{"task_id": "a"}]})
    save_latest(repo_root, "agents.json", {"agents": [{"agent_id": "x"}, {"agent_id": "y"}]})
    save_latest(repo_root, "benchmark-results.json", {"results": [
        {"task_category": "bugfix", "agent_id": "cursor", "pass_rate_bucket": "75-100",
         "risk_status": "none", "cost_bucket": "low", "latency_bucket": "low"},
    ]})
    save_record(repo_root, "benchmarks", "ctbench_a",
                {"attempts_run": 12, "attempts_skipped": 0})
    save_record(repo_root, "routing", "ctroute_a", {"decision": "route_to_human"})
    save_record(repo_root, "routing", "ctroute_b", {"decision": "route_to_agent"})
    save_record(repo_root, "shadows", "ctshadow_a", {"decision_match": False})
    save_record(repo_root, "shadows", "ctshadow_b", {"decision_match": True})
    save_record(repo_root, "monitors", "ctmon_a", {"decision": "monitor_pause"})
    save_record(repo_root, "monitors", "ctmon_b", {"decision": "monitor_block"})
    save_record(repo_root, "monitors", "ctmon_c", {"decision": "monitor_warn"})
    save_record(repo_root, "interventions", "ctintv_a", {"action": "require_human"})


def test_metrics_from_local_data(tmp_path: Path) -> None:
    _seed(tmp_path)
    metrics = compute_metrics(tmp_path)
    assert metrics["tasks_mined"] == 2
    assert metrics["tasks_classified"] == 1
    assert metrics["agents_registered"] == 2
    assert metrics["benchmark_attempts_run"] == 12
    assert metrics["routing_decisions"] == 2
    assert metrics["shadow_mode_matches"] == 1
    assert metrics["shadow_mode_mismatches"] == 1
    assert metrics["monitor_warnings"] == 1
    assert metrics["monitor_pauses"] == 1
    assert metrics["monitor_blocks"] == 1


def test_human_handoffs_and_estimate(tmp_path: Path) -> None:
    _seed(tmp_path)
    metrics = compute_metrics(tmp_path)
    # one routing route_to_human + one intervention require_human.
    assert metrics["human_handoffs"] == 2
    # conservative estimate = pauses + blocks.
    assert metrics["unsafe_runs_prevented_estimate"] == 2


def test_by_category(tmp_path: Path) -> None:
    _seed(tmp_path)
    metrics = compute_metrics(tmp_path)
    by_category = metrics["by_category"]
    assert "bugfix" in by_category
    assert by_category["bugfix"]["cursor"]["pass_rate_bucket"] == "75-100"


def test_labels_and_no_fake_metrics(tmp_path: Path) -> None:
    _seed(tmp_path)
    metrics = compute_metrics(tmp_path)
    labels = metrics["labels"]
    assert "unsafe_runs_prevented_estimate" in labels["estimates"]
    blob = json.dumps(metrics)
    for forbidden in ("revenue", "customer", "production", "ARR", "$"):
        assert forbidden not in blob.replace("No production, customer, or revenue metrics.", "")


def test_report_html_labels_estimates(tmp_path: Path) -> None:
    _seed(tmp_path)
    html = metrics_report_html(compute_metrics(tmp_path))
    assert "estimate" in html
    assert "No production, customer, or revenue metrics" in html


def test_empty_repo(tmp_path: Path) -> None:
    init_layout(tmp_path)
    metrics = compute_metrics(tmp_path)
    assert metrics["tasks_mined"] == 0
    assert metrics["unsafe_runs_prevented_estimate"] == 0


def test_metrics_names_count() -> None:
    assert len(METRICS) == 17
