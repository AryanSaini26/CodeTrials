"""Performance and scalability benchmarks for the context graph and influence analyzer.

Builds synthetic provenance graphs of a given size and measures graph construction
and influence-traversal time. Traversal is bounded by a visited-set, so cycles and
degenerate graphs stay safe. Used to confirm 1k/10k-node graphs build and analyze
without blowing up.
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass

from codetrials.context_firewall.influence import analyze_influence
from codetrials.context_firewall.model import (
    ContextEdge,
    ContextNode,
    ContextProvenanceGraph,
)


@dataclass(frozen=True, slots=True)
class BenchmarkResult:
    label: str
    nodes: int
    edges: int
    elapsed_ms: float

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def build_synthetic_graph(
    nodes: int, *, action_count: int = 5, with_cycle: bool = False,
) -> ContextProvenanceGraph:
    """Build a synthetic graph: ``nodes`` context units feeding ``action_count`` actions."""
    graph_nodes: list[ContextNode] = [
        ContextNode("intent:0", "intent", "user intent"),
        ContextNode("agent_step:0", "agent_step", "agent step"),
    ]
    edges: list[ContextEdge] = [ContextEdge("intent:0", "agent_step:0", "referenced_by_agent")]
    for index in range(action_count):
        graph_nodes.append(ContextNode(f"act:{index}", "runtime_action", "run_command"))
        edges.append(ContextEdge("agent_step:0", f"act:{index}", "influenced_action"))
    for index in range(nodes):
        cid = f"ctx:{index}"
        graph_nodes.append(ContextNode(cid, "context_unit", "repo_docs/untrusted_context"))
        edges.append(ContextEdge(cid, "agent_step:0", "provided_to_agent"))
        if action_count:
            edges.append(ContextEdge(cid, f"act:{index % action_count}", "influenced_action"))
    if with_cycle and nodes >= 2:
        # Introduce a benign cycle between two context units.
        edges.append(ContextEdge("ctx:0", "ctx:1", "referenced_by_agent"))
        edges.append(ContextEdge("ctx:1", "ctx:0", "referenced_by_agent"))
    return ContextProvenanceGraph(
        graph_id="synthetic", session_id="synthetic",
        nodes=tuple(graph_nodes), edges=tuple(edges),
    )


def benchmark_graph(nodes: int) -> BenchmarkResult:
    start = time.perf_counter()
    graph = build_synthetic_graph(nodes)
    elapsed = (time.perf_counter() - start) * 1000
    return BenchmarkResult("graph", len(graph.nodes), len(graph.edges), round(elapsed, 3))


def benchmark_influence(paths: int) -> BenchmarkResult:
    graph = build_synthetic_graph(paths)
    start = time.perf_counter()
    report = analyze_influence(graph)
    elapsed = (time.perf_counter() - start) * 1000
    total_paths = sum(len(a.influence_paths) for a in report.actions)
    return BenchmarkResult("influence", len(graph.nodes), total_paths, round(elapsed, 3))


def benchmark_cycle_safe(nodes: int = 100) -> BenchmarkResult:
    """Confirm influence analysis terminates on a graph containing a cycle."""
    graph = build_synthetic_graph(nodes, with_cycle=True)
    start = time.perf_counter()
    analyze_influence(graph)
    elapsed = (time.perf_counter() - start) * 1000
    return BenchmarkResult("cycle-safe", len(graph.nodes), len(graph.edges), round(elapsed, 3))


def benchmark_report_html(results: list[BenchmarkResult]) -> str:
    rows = "".join(
        f"<tr><td>{r.label}</td><td>{r.nodes}</td><td>{r.edges}</td>"
        f"<td>{r.elapsed_ms} ms</td></tr>"
        for r in results
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Context benchmark</title>"
        "</head><body><h1>Context Firewall benchmark</h1>"
        "<table border='1' cellpadding='6'><tr><th>Benchmark</th><th>Nodes</th>"
        f"<th>Edges/Paths</th><th>Elapsed</th></tr>{rows}</table></body></html>\n"
    )
