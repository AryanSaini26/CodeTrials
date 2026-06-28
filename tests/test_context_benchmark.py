from __future__ import annotations

from codetrials.context_firewall.benchmark import (
    benchmark_cycle_safe,
    benchmark_graph,
    benchmark_influence,
    benchmark_report_html,
    build_synthetic_graph,
)
from codetrials.context_firewall.influence import analyze_influence


def test_graph_1k() -> None:
    result = benchmark_graph(1000)
    assert result.nodes >= 1000
    assert result.elapsed_ms >= 0


def test_graph_10k_completes() -> None:
    result = benchmark_graph(10000)
    assert result.nodes >= 10000


def test_influence_1k_bounded() -> None:
    result = benchmark_influence(1000)
    assert result.label == "influence"
    assert result.edges >= 1000  # influence paths found


def test_cycle_safe_terminates() -> None:
    # The key property: this returns rather than hanging.
    result = benchmark_cycle_safe(50)
    assert result.label == "cycle-safe"


def test_degenerate_graph_no_actions() -> None:
    graph = build_synthetic_graph(10, action_count=0)
    report = analyze_influence(graph)
    assert report.actions == ()


def test_report_renders() -> None:
    results = [benchmark_graph(10), benchmark_influence(10)]
    assert "Context Firewall benchmark" in benchmark_report_html(results)
