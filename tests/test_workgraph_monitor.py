# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 14: node monitor integration."""

from __future__ import annotations

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.demo_fixture import build_demo_fixture
from codetrials.workgraph.execute import run_result_from_dict
from codetrials.workgraph.monitor import explain_monitor, monitor_from_dict, summarize_monitor
from tests.workgraph_fixtures import artifacts


def test_clean_monitor() -> None:
    arts = artifacts("feature")
    summary = monitor_from_dict(arts.monitor_summary)
    assert summary.graph_monitor_decision in {"monitor_continue", "monitor_warn"}
    assert find_forbidden_keys(arts.monitor_summary) == []


def test_pause_blocks_downstream() -> None:
    fixture = build_demo_fixture("monitor-pause-workflow")
    summary = monitor_from_dict(fixture.artifacts.monitor_summary)
    assert summary.paused_nodes
    assert "WORKGRAPH_NODE_MONITOR_PAUSE" in summary.reason_codes
    recomputed = summarize_monitor(fixture.graph, run_result_from_dict(fixture.artifacts.run))
    assert recomputed.monitor_id in explain_monitor(recomputed)

