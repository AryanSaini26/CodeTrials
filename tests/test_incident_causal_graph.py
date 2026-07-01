from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    build_causal_graph,
    causal_graph_to_dot,
    incident_latest_dir,
    link_release_file,
    load_incident_signal_file,
    save_incident_signal,
    save_release_linkage,
)
from tests.git_helpers import create_repository

runner = CliRunner()
INCIDENTS = Path(__file__).parents[1] / "fixtures" / "incidents"
RELEASES = Path(__file__).parents[1] / "fixtures" / "releases"


def test_causal_graph_generated_for_payment_regression_fixture() -> None:
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    linkage = link_release_file(signal, RELEASES / "incident-matching-release.json")
    graph = build_causal_graph(signal, linkage=linkage)

    kinds = {node.kind for node in graph.nodes}
    relationships = {edge.relationship for edge in graph.edges}
    assert {"incident", "signal", "monitor", "release_candidate", "ai_change", "service"} <= kinds
    assert {"occurred_after", "affected", "touched_by_change", "monitored_by"} <= relationships
    blob = json.dumps(graph.to_dict()).lower()
    for forbidden in ("raw logs", "customer data", "/users/", "password"):
        assert forbidden not in blob


def test_causal_graph_generated_for_auth_regression_fixture() -> None:
    signal = load_incident_signal_file(INCIDENTS / "critical-auth-signal.json")
    graph = build_causal_graph(signal)

    assert any(node.kind == "service" and "auth" in node.node_id for node in graph.nodes)
    assert any(edge.relationship == "monitored_by" for edge in graph.edges)


def test_causal_graph_dot_export() -> None:
    signal = load_incident_signal_file(INCIDENTS / "critical-auth-signal.json")
    dot = causal_graph_to_dot(build_causal_graph(signal))
    assert dot.startswith("digraph codetrials_incident")
    assert "auth_failure_rate" in dot


def test_causal_graph_cli_build_export_and_explain(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    linkage = link_release_file(signal, RELEASES / "incident-matching-release.json")
    save_incident_signal(root, signal)
    save_release_linkage(root, linkage)
    graph_json = tmp_path / "causal-graph.json"
    graph_dot = tmp_path / "causal-graph.dot"

    build_result = runner.invoke(
        app,
        ["incident", "causal-graph", "latest", "--out", str(graph_json)],
    )
    export_result = runner.invoke(
        app,
        [
            "incident",
            "causal-graph",
            "export",
            "latest",
            "--format",
            "dot",
            "--out",
            str(graph_dot),
        ],
    )
    explain_result = runner.invoke(app, ["incident", "causal-graph", "explain", "latest"])

    assert build_result.exit_code == 0
    assert "Built causal graph" in build_result.output
    assert export_result.exit_code == 0
    assert graph_dot.read_text(encoding="utf-8").startswith("digraph")
    assert explain_result.exit_code == 0
    assert "Incident causal evidence graph" in explain_result.output
    saved = json.loads(
        (incident_latest_dir(root) / "causal-graph.json").read_text(encoding="utf-8")
    )
    assert saved["incident_id"] == signal.incident_id
    assert graph_json.is_file()
