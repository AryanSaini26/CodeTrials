"""Deterministic agentic exposure demo fixtures and demo pack (Phase 18).

Runs the full source-free exposure pipeline end to end for a scenario — graph, paths, blast-radius
simulation, choke points, counterfactual policy result, scorecard, remediation plan, evidence
bundle, signed proof, report, and feeds — and bundles the artifacts. The demo pack writes the
source-free artifacts and demo scripts to a directory. No live external calls; local/demo labeled.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.exposure.chokepoints import find_chokepoints
from codetrials.exposure.evidence import build_bundle
from codetrials.exposure.feeds import build_feed, feed_filename
from codetrials.exposure.graph import build_from_fixture
from codetrials.exposure.paths import enumerate_paths
from codetrials.exposure.policy_sim import default_template, parse_policy, run_policy_simulation
from codetrials.exposure.proof import build_proof, verify_proof
from codetrials.exposure.reasons import FEED_TARGETS
from codetrials.exposure.remediation import build_plan
from codetrials.exposure.reports import build_check, build_report, render_html, render_markdown
from codetrials.exposure.scorecard import build_scorecard
from codetrials.exposure.simulate import simulate

DEMO_SCENARIOS: tuple[str, ...] = (
    "exposure-default",
    "compromised-agent",
    "clean-low-exposure",
)


def _n(id_: str, category: str, risk: str) -> dict[str, object]:
    return {"id": id_, "category": category, "key": id_, "risk_bucket": risk}


def _e(category: str, src: str, tgt: str, status: str) -> dict[str, object]:
    return {"category": category, "source": src, "target": tgt, "status_bucket": status}


def _graph_for(scenario: str) -> dict[str, object]:
    if scenario == "clean-low-exposure":
        nodes = [
            _n("a", "agent_identity", "low"), _n("env", "authorization_envelope", "low"),
            _n("tool", "mcp_tool", "low"), _n("gw", "gateway_decision", "low"),
            _n("proof", "proof", "low")]
        edges = [
            _e("authorized_for", "a", "env", "blocked"),
            _e("can_use_tool", "env", "tool", "blocked"),
            _e("evaluated_by_gateway", "env", "gw", "gated"),
            _e("covered_by_proof", "env", "proof", "gated")]
        return build_from_fixture({"nodes": nodes, "edges": edges})
    # exposure-default and compromised-agent share the elevated demo graph.
    nodes = [
        _n("a", "agent_identity", "medium"), _n("del", "delegation", "high"),
        _n("env", "authorization_envelope", "high"), _n("cred", "credential_scope", "high"),
        _n("srv", "mcp_server", "medium"), _n("tool", "mcp_tool", "high"),
        _n("gh", "github_scope", "medium"), _n("ci", "ci_scope", "medium"),
        _n("ch", "agentic_change", "medium"), _n("gw", "gateway_decision", "low"),
        _n("trust", "trust_gap", "medium"), _n("proof", "proof", "low")]
    edges = [
        _e("delegated_to", "del", "a", "review_required"),
        _e("authorized_for", "a", "env", "gated"),
        _e("authorized_for", "env", "cred", "review_required"),
        _e("can_use_tool", "env", "tool", "unblocked"),
        _e("can_access_mcp", "tool", "srv", "unblocked"),
        _e("can_write_github", "env", "gh", "gated"),
        _e("can_trigger_ci", "env", "ci", "gated"),
        _e("can_create_change", "gh", "ch", "review_required"),
        _e("evaluated_by_gateway", "ch", "gw", "gated"),
        _e("has_trust_gap", "ch", "trust", "review_required"),
        _e("covered_by_proof", "ch", "proof", "unblocked")]
    return build_from_fixture({"nodes": nodes, "edges": edges})


def build_demo_fixture(scenario: str) -> dict[str, object]:
    """Build a deterministic agentic exposure demo fixture for a scenario."""
    if scenario not in DEMO_SCENARIOS:
        raise ValueError(f"unknown demo scenario: {scenario}")

    sim_scenario = "compromised-agent"
    graph = _graph_for(scenario)
    paths = enumerate_paths(graph)
    blast = simulate(sim_scenario, graph)
    chokepoints = find_chokepoints(paths)
    policy = run_policy_simulation(parse_policy(default_template()), graph)
    scorecard = build_scorecard(graph, paths=paths, blast_radius=blast)
    remediation = build_plan(chokepoints, scorecard, blast)

    artifacts: dict[str, object] = {
        "exposure-graph.json": graph,
        "exposure-paths.json": paths,
        "blast-radius-simulation.json": blast,
        "control-chokepoints.json": chokepoints,
        "counterfactual-policy-result.json": policy,
        "exposure-scorecard.json": scorecard,
        "exposure-remediation-plan.json": remediation,
    }
    bundle = build_bundle(artifacts)
    artifacts["exposure-evidence-bundle.json"] = bundle
    proof = build_proof(bundle, scorecard)
    artifacts["agentic-exposure-proof.json"] = proof

    report = build_report({
        "graph": graph, "paths": paths, "blast_radius": blast, "chokepoints": chokepoints,
        "policy": policy, "scorecard": scorecard, "remediation": remediation, "proof": proof})
    artifacts["agentic-exposure-report.md"] = render_markdown(report)
    artifacts["agentic-exposure-report.html"] = render_html(report)
    check = build_check(report)
    artifacts["exposure-check.json"] = check

    for target in FEED_TARGETS:
        feed = build_feed(
            target, graph=graph, paths=paths, blast_radius=blast, chokepoints=chokepoints,
            remediation=remediation, scorecard=scorecard, proof=proof)
        artifacts[feed_filename(target)] = feed

    return {
        "scenario": scenario,
        "artifacts": artifacts,
        "proof": proof,
        "proof_valid": verify_proof(proof),
        "overall_exposure_bucket": str(scorecard["overall_exposure_bucket"]),
        "blast_radius_bucket": str(blast["blast_radius_bucket"]),
        "check_conclusion": str(check["conclusion"]),
    }


_DEMO_SCRIPT_3MIN = """# Agentic Exposure — 3-minute demo (local_demo)

1. `codetrials exposure graph build --from .codetrials` — build the source-free exposure graph.
2. `codetrials exposure blast-radius simulate --scenario compromised-agent` — simulate blast radius.
3. `codetrials exposure chokepoints find` — see the controls that cut the most risky paths.
4. `codetrials exposure proof latest && codetrials exposure proof verify ...` — prove the result.

Everything shown is categories, buckets, and hashes only — no source, no cloud, no secrets.
"""

_DEMO_SCRIPT_10MIN = """# Agentic Exposure — 10-minute demo (local_demo)

Walk the full pipeline: graph -> paths -> blast radius -> choke points -> counterfactual policy
simulation -> scorecard -> remediation (dry-run) -> evidence bundle -> signed proof -> report ->
feeds. Emphasize the boundary: CodeTrials is not a cloud scanner and not an IAM/PAM. It never scans
real clouds, identity providers, or networks; simulations are safe and non-exploitative;
remediation is dry-run and confirm-gated. Close on `codetrials exposure proof verify`.
"""

_SCREENSHOT_CHECKLIST = """# Agentic Exposure — screenshot checklist

- [ ] /exposure overview with scorecard, blast-radius, and proof panels
- [ ] /exposure/graph interactive Exposure Graph (agent -> ... -> proof)
- [ ] /exposure/blast-radius simulator with reachable categories and control gaps
- [ ] /exposure/chokepoints ranked by bucketed impact
- [ ] /exposure/policy-simulator before/after blast radius
- [ ] /exposure/remediation dry-run plan
- [ ] /exposure/proof signed proof panel
- [ ] Every page shows the source-free banner and a local_demo label
"""


def write_demo_pack(out_dir: Path, *, scenario: str = "exposure-default") -> list[Path]:
    """Write the source-free demo artifacts and scripts for a scenario to a directory."""
    fixture = build_demo_fixture(scenario)
    artifacts = cast("dict[str, object]", fixture["artifacts"])
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for name, payload in artifacts.items():
        path = out_dir / name
        if isinstance(payload, str):
            path.write_text(payload, encoding="utf-8")
        else:
            path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        written.append(path)

    readme = (
        "# Agentic Exposure demo pack (local_demo)\n\n"
        f"Scenario: {scenario}. Overall exposure: {fixture['overall_exposure_bucket']}. "
        f"Blast radius: {fixture['blast_radius_bucket']}. "
        f"Proof valid: {fixture['proof_valid']}.\n\n"
        "Source-free: categories, buckets, and hashes only. Simulations are safe and "
        "non-exploitative; remediation is dry-run. CodeTrials is not a cloud scanner or IAM/PAM.\n")
    for name, text in (
        ("README.md", readme), ("demo-script-3min.md", _DEMO_SCRIPT_3MIN),
        ("demo-script-10min.md", _DEMO_SCRIPT_10MIN),
        ("screenshot-checklist.md", _SCREENSHOT_CHECKLIST)):
        path = out_dir / name
        path.write_text(text, encoding="utf-8")
        written.append(path)

    summary = {
        "scenario": scenario,
        "overall_exposure_bucket": fixture["overall_exposure_bucket"],
        "blast_radius_bucket": fixture["blast_radius_bucket"],
        "check_conclusion": fixture["check_conclusion"],
        "proof_valid": fixture["proof_valid"],
        "artifact_count": len(artifacts),
        "label": "local_demo",
    }
    summary_path = out_dir / "demo-pack-summary.json"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    written.append(summary_path)
    return written
