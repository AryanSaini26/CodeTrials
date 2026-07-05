# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 25: metrics."""

from __future__ import annotations

from pathlib import Path

from codetrials.gateway.metrics import compute_metrics, metrics_report_html
from codetrials.gateway.store import init_layout, save_record


def test_metrics_from_local_records(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_record(tmp_path, "agents", "a1", {"agent_id": "x"})
    save_record(tmp_path, "tools", "t1", {"tool_id": "y"})
    metrics = compute_metrics(tmp_path)
    assert "demo" in str(metrics["source"]).lower() or "estimate" in str(metrics["source"]).lower()
    assert metrics["agents_registered"] == 1
    assert "<table" in metrics_report_html(metrics)
