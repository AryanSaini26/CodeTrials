"""Deterministic WorkGraph benchmark suite (Phase 34).

Runs named orchestration scenarios through the full pipeline offline and checks the expected
WorkGraph signal (a graph status, a routing/monitor/integration/release decision, or a playbook
outcome). Fixtures are safe and synthetic; reports are labeled demo/local.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import cast

from codetrials.workgraph.demo_fixture import DemoFixture, build_demo_fixture
from codetrials.workgraph.playbook import compile_playbook, match_playbook

BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "simple-docs-workflow",
    "backend-feature-workflow",
    "fullstack-feature-workflow",
    "database-migration-workflow",
    "security-fix-workflow",
    "auth-change-human-required",
    "payment-change-release-gated",
    "node-failure-retry",
    "node-monitor-pause",
    "fallback-agent-node",
    "integration-conflict",
    "release-gate-block",
    "playbook-compile-success",
    "playbook-reuse",
)

_FIXTURE: dict[str, str] = {
    "simple-docs-workflow": "playbook-compile-workflow",
    "backend-feature-workflow": "backend-feature-workflow",
    "fullstack-feature-workflow": "fullstack-feature-workflow",
    "database-migration-workflow": "database-migration-workflow",
    "security-fix-workflow": "security-fix-workflow",
    "auth-change-human-required": "auth-human-required",
    "payment-change-release-gated": "payment-release-gated",
    "node-failure-retry": "node-retry-workflow",
    "node-monitor-pause": "monitor-pause-workflow",
    "fallback-agent-node": "backend-feature-workflow",
    "integration-conflict": "integration-conflict-workflow",
    "release-gate-block": "integration-conflict-workflow",
    "playbook-compile-success": "playbook-compile-workflow",
    "playbook-reuse": "playbook-reuse-workflow",
}


def _has_human(fixture: DemoFixture) -> bool:
    return any(str(n.get("status")) == "node_human_required"
               for n in cast("list[dict[str, object]]",
                             fixture.artifacts.node_verification.get("node_verifications", [])))


def _has_fallback(fixture: DemoFixture) -> bool:
    return any(str(r.get("fallback_agent")) not in {"", str(r.get("preferred_agent"))}
               for r in cast("list[dict[str, object]]",
                             fixture.artifacts.routing.get("routes", [])))


_EXPECT: dict[str, Callable[[DemoFixture], bool]] = {
    "simple-docs-workflow": lambda f: f.artifacts.graph_status == "graph_verified",
    "backend-feature-workflow": lambda f: f.artifacts.graph_status in {
        "graph_verified", "graph_partially_verified"},
    "fullstack-feature-workflow": lambda f: len(cast("list[object]",
                                                     f.artifacts.workgraph.get("nodes", []))) >= 6,
    "database-migration-workflow": lambda f: "release_assurance" in str(
        f.artifacts.workgraph.get("global_guardrails")) or bool(
        f.artifacts.approval_plan.get("release_assurance_required")),
    "security-fix-workflow": _has_human,
    "auth-change-human-required": _has_human,
    "payment-change-release-gated": lambda f: str(
        f.artifacts.release_gate.get("decision")) in {
        "release_requires_approval", "release_hold", "release_blocked"},
    "node-failure-retry": lambda f: bool(
        cast("list[object]", f.artifacts.retry_plan.get("outcomes", []))),
    "node-monitor-pause": lambda f: bool(
        cast("list[object]", f.artifacts.monitor_summary.get("paused_nodes", []))),
    "fallback-agent-node": _has_fallback,
    "integration-conflict": lambda f: bool(f.artifacts.conflicts.get("blocks_integration")),
    "release-gate-block": lambda f: str(
        f.artifacts.release_gate.get("decision")) == "release_blocked",
    "playbook-compile-success": lambda f: _playbook_compiles(f),
    "playbook-reuse": lambda f: _playbook_reuses(f),
}


def _playbook_compiles(fixture: DemoFixture) -> bool:
    try:
        return compile_playbook(fixture.artifacts).status == "playbook_verified"
    except Exception:
        return False


def _playbook_reuses(fixture: DemoFixture) -> bool:
    try:
        playbook = compile_playbook(fixture.artifacts)
        return match_playbook(playbook, fixture.requirement).matched
    except Exception:
        return False


@dataclass(frozen=True, slots=True)
class BenchmarkCase:
    scenario: str
    matched: bool
    detail: str

    def to_dict(self) -> dict[str, object]:
        return {"scenario": self.scenario, "matched": self.matched, "detail": self.detail}


def run_scenario(scenario: str) -> BenchmarkCase:
    if scenario not in _EXPECT:
        raise ValueError(f"unknown benchmark scenario: {scenario}")
    fixture = build_demo_fixture(_FIXTURE[scenario])
    matched = _EXPECT[scenario](fixture)
    detail = (f"status={fixture.artifacts.graph_status}, "
              f"release={fixture.artifacts.release_gate.get('decision')}")
    return BenchmarkCase(scenario=scenario, matched=matched, detail=detail)


def run_workgraph_benchmark(scenario: str = "all") -> list[BenchmarkCase]:
    if scenario == "all":
        return [run_scenario(s) for s in BENCHMARK_SCENARIOS]
    return [run_scenario(scenario)]


def benchmark_report_html(cases: list[BenchmarkCase]) -> str:
    import html

    rows = "".join(
        f"<tr><td>{html.escape(c.scenario)}</td>"
        f"<td>{'match' if c.matched else 'MISS'}</td>"
        f"<td>{html.escape(c.detail)}</td></tr>"
        for c in cases
    ) or "<tr><td colspan='3'>No cases</td></tr>"
    passed = sum(1 for c in cases if c.matched)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>WorkGraph benchmark</title></head><body>"
        "<h1>WorkGraph benchmark suite</h1>"
        f"<p>{passed}/{len(cases)} scenarios matched (synthetic/local demo data).</p>"
        "<table border='1' cellpadding='6'><tr><th>Scenario</th><th>Result</th>"
        f"<th>Detail</th></tr>{rows}</table>"
        "<p><em>Deterministic, local, synthetic benchmark. No production data.</em></p>"
        "</body></html>\n"
    )
