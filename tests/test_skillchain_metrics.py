# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 25: metrics."""

from __future__ import annotations

from pathlib import Path

from codetrials.skillchain.metrics import compute_metrics, metrics_report_html
from codetrials.skillchain.store import init_layout, save_record


def test_metrics_from_local_records(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_record(tmp_path, "packages", "k1", {"name": "x"})
    metrics = compute_metrics(tmp_path)
    assert "demo" in str(metrics["source"]).lower() or "estimate" in str(metrics["source"]).lower()
    assert metrics["packages_created"] == 1
    assert "<table" in metrics_report_html(metrics)
