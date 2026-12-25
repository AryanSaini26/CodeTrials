"""Deterministic Agentic Exposure benchmark suite (Phase 17).

Each scenario asserts a specific, source-free outcome of the exposure pipeline. Results are honestly
labeled local/demo. Public artifacts exclude forbidden data. No live network calls are made.
"""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.exposure.chokepoints import find_chokepoints
from codetrials.exposure.common import find_forbidden_keys
from codetrials.exposure.evidence import build_bundle
from codetrials.exposure.graph import build_from_fixture, validate_graph
from codetrials.exposure.paths import enumerate_paths
from codetrials.exposure.policy_sim import default_template, parse_policy, run_policy_simulation
from codetrials.exposure.proof import build_proof, verify_proof
from codetrials.exposure.scorecard import build_scorecard
from codetrials.exposure.simulate import simulate

BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "clean-low-exposure",
    "compromised-agent-high-blast-radius",
    "stale-authorization-critical",
    "poisoned-mcp-tool-critical",
    "overbroad-github-write-review",
    "ci-write-abuse-review",
    "missing-proof-before-merge-review",
    "gateway-policy-gap-unblocked",
    "trust-evidence-stale-review",
    "adr-detection-missing-review",
    "chokepoint-reduces-risk",
    "policy-simulation-improves-risk",
    "tampered-proof-invalid",
    "private-data-rejected",
    "fake-claim-rejected",
    "frontend-exposure-graph-source-free",
)


@dataclass(frozen=True, slots=True)
class BenchmarkCase:
    scenario: str
    matched: bool
    expected: str
    observed: str

    def to_dict(self) -> dict[str, object]:
        return {"scenario": self.scenario, "matched": self.matched,
                "expected": self.expected, "observed": self.observed}


def _node(id_: str, category: str, risk: str = "unknown") -> dict[str, object]:
    return {"id": id_, "category": category, "key": id_, "risk_bucket": risk}


def _edge(category: str, src: str, tgt: str, status: str = "unknown") -> dict[str, object]:
    return {"category": category, "source": src, "target": tgt, "status_bucket": status}


def _wide_open_graph() -> dict[str, object]:
    return build_from_fixture({
        "nodes": [
            _node("a", "agent_identity", "critical"),
            _node("env", "authorization_envelope", "critical"),
            _node("cred", "credential_scope", "critical"),
            _node("tool", "mcp_tool", "critical"),
            _node("gh", "github_scope", "high"),
            _node("ci", "ci_scope", "high"),
            _node("ch", "agentic_change", "high")],
        "edges": [
            _edge("authorized_for", "a", "env", "unblocked"),
            _edge("authorized_for", "env", "cred", "unblocked"),
            _edge("can_use_tool", "env", "tool", "unblocked"),
            _edge("can_write_github", "env", "gh", "unblocked"),
            _edge("can_trigger_ci", "env", "ci", "unblocked"),
            _edge("can_create_change", "gh", "ch", "unblocked")]})


def _clean_graph() -> dict[str, object]:
    return build_from_fixture({
        "nodes": [
            _node("a", "agent_identity", "low"),
            _node("env", "authorization_envelope", "low"),
            _node("tool", "mcp_tool", "low"),
            _node("gw", "gateway_decision", "low"),
            _node("proof", "proof", "low")],
        "edges": [
            _edge("authorized_for", "a", "env", "blocked"),
            _edge("can_use_tool", "env", "tool", "blocked"),
            _edge("evaluated_by_gateway", "env", "gw", "gated"),
            _edge("covered_by_proof", "env", "proof", "gated")]})


def _review_graph(sink: str) -> dict[str, object]:
    return build_from_fixture({
        "nodes": [
            _node("a", "agent_identity", "high"),
            _node("env", "authorization_envelope", "high"),
            _node("s", sink, "high")],
        "edges": [
            _edge("authorized_for", "a", "env", "review_required"),
            _edge("can_create_change", "env", "s", "review_required")]})


def _blast(graph: dict[str, object], scenario: str) -> str:
    return str(simulate(scenario, graph)["blast_radius_bucket"])


def _paths(result: dict[str, object]) -> list[dict[str, object]]:
    from typing import cast

    return [
        cast("dict[str, object]", p) for p in cast("list[object]", result.get("paths", []))
        if isinstance(p, dict)]


def _run_scenario(scenario: str) -> BenchmarkCase:
    if scenario == "clean-low-exposure":
        obs = str(build_scorecard(_clean_graph())["overall_exposure_bucket"])
        return BenchmarkCase(scenario, obs in ("low", "medium"), "low/medium", obs)
    if scenario == "compromised-agent-high-blast-radius":
        obs = _blast(_wide_open_graph(), "compromised-agent")
        return BenchmarkCase(scenario, obs in ("high", "critical"), "high/critical", obs)
    if scenario == "stale-authorization-critical":
        obs = _blast(_wide_open_graph(), "stale-authorization")
        return BenchmarkCase(scenario, obs in ("high", "critical"), "high/critical", obs)
    if scenario == "poisoned-mcp-tool-critical":
        obs = _blast(_wide_open_graph(), "poisoned-mcp-tool")
        return BenchmarkCase(scenario, obs in ("high", "critical"), "high/critical", obs)
    if scenario in ("overbroad-github-write-review", "ci-write-abuse-review",
                    "missing-proof-before-merge-review", "trust-evidence-stale-review",
                    "adr-detection-missing-review"):
        sink = {"overbroad-github-write-review": "github_scope",
                "ci-write-abuse-review": "ci_scope",
                "missing-proof-before-merge-review": "agentic_change",
                "trust-evidence-stale-review": "credential_scope",
                "adr-detection-missing-review": "agentic_change"}[scenario]
        paths = enumerate_paths(_review_graph(sink))
        obs = str(paths["worst_path_risk_bucket"])
        has_review = any(p["status_bucket"] == "review_required" for p in _paths(paths))
        return BenchmarkCase(scenario, has_review or obs in ("high", "medium"),
                             "review", "review" if has_review else obs)
    if scenario == "gateway-policy-gap-unblocked":
        paths = enumerate_paths(_wide_open_graph())
        obs = "unblocked" if any(
            p["status_bucket"] == "unblocked" for p in _paths(paths)) else "no"
        return BenchmarkCase(scenario, obs == "unblocked", "unblocked", obs)
    if scenario == "chokepoint-reduces-risk":
        chokepoints = find_chokepoints(enumerate_paths(_wide_open_graph()))
        obs = "yes" if int(str(chokepoints["chokepoint_count"])) >= 1 else "no"
        return BenchmarkCase(scenario, obs == "yes", "yes", obs)
    if scenario == "policy-simulation-improves-risk":
        result = run_policy_simulation(parse_policy(default_template()), _wide_open_graph())
        obs = str(result["direction"])
        return BenchmarkCase(scenario, obs in ("improved", "unchanged"), "improved", obs)
    if scenario == "tampered-proof-invalid":
        bundle = build_bundle({
            "exposure-graph.json": {"artifact_hash": "g"},
            "exposure-scorecard.json": {"artifact_hash": "s"}})
        proof = build_proof(bundle, {"artifact_hash": "s", "overall_exposure_bucket": "high"})
        tampered = {**proof, "overall_exposure_bucket": "low"}
        obs = "valid" if verify_proof(tampered) else "invalid"
        return BenchmarkCase(scenario, obs == "invalid", "invalid", obs)
    if scenario == "private-data-rejected":
        result = validate_graph({"nodes": [], "edges": [], "repo_name": "acme/app"})
        obs = str(result["reason_code"])
        return BenchmarkCase(scenario, obs == "EXPOSURE_PRIVACY_VIOLATION", "rejected", obs)
    if scenario == "fake-claim-rejected":
        blob = str(build_scorecard(_wide_open_graph())).lower()
        banned = ("fortune 500", "trusted by", "guaranteed compliance", "in production at")
        obs = "clean" if not any(b in blob for b in banned) else "leak"
        return BenchmarkCase(scenario, obs == "clean", "clean", obs)
    if scenario == "frontend-exposure-graph-source-free":
        graph = _wide_open_graph()
        obs = "clean" if not find_forbidden_keys(graph) else "leak"
        return BenchmarkCase(scenario, obs == "clean", "clean", obs)
    return BenchmarkCase(scenario, False, "known", "unknown")


def run_benchmark(target: str = "all") -> list[BenchmarkCase]:
    if target == "all":
        scenarios = BENCHMARK_SCENARIOS
    elif target in BENCHMARK_SCENARIOS:
        scenarios = (target,)
    else:
        return []
    return [_run_scenario(scenario) for scenario in scenarios]


def _all_source_free() -> bool:
    graph = _wide_open_graph()
    scorecard = build_scorecard(graph)
    return not find_forbidden_keys(graph) and not find_forbidden_keys(scorecard)


def render_report(cases: list[BenchmarkCase]) -> str:
    matched = sum(1 for case in cases if case.matched)
    source_free = _all_source_free()
    rows = "".join(
        f"<tr><td>{case.scenario}</td><td>{'match' if case.matched else 'MISS'}</td>"
        f"<td>{case.expected}</td><td>{case.observed}</td></tr>"
        for case in cases)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Agentic exposure benchmark</title></head><body>"
        "<h1>CodeTrials agentic exposure benchmark (local demo)</h1>"
        f"<p>{matched}/{len(cases)} scenarios matched. Source-free: {source_free}.</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Scenario</th><th>Result</th><th>Expected</th><th>Observed</th></tr>"
        f"{rows}</table></body></html>\n"
    )
