# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 30: WorkGraph metrics."""

from __future__ import annotations

from pathlib import Path
from typing import cast

from codetrials.workgraph.metrics import compute_metrics, metrics_report_html
from codetrials.workgraph.pipeline import run_pipeline
from codetrials.workgraph.store import init_layout, save_latest
from tests.workgraph_fixtures import compiled


def test_metrics_from_local_records(tmp_path: Path) -> None:
    init_layout(tmp_path)
    req, graph = compiled("feature")
    artifacts = run_pipeline(req, graph, repo_root=tmp_path)
    for name, payload in artifacts.as_map().items():
        save_latest(tmp_path, name, payload)
    metrics = compute_metrics(tmp_path)
    assert "demo" in str(metrics["source"]).lower() or "estimate" in str(metrics["source"]).lower()
    assert int(cast("int", metrics["nodes_verified"])) >= 0
    assert "<table" in metrics_report_html(metrics)
