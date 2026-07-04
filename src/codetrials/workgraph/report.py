"""WorkGraph report (Phase 24).

Renders a polished report (HTML or Markdown) for technical reviewers and engineering leaders:
requirement, impact, graph overview, node statuses, monitor/interventions, verification,
integration, release gate, cost, incident feedback, playbook candidate, limitations, and proof.
Buckets and categories only; no source, diffs, or individual metrics.
"""

from __future__ import annotations

import html
from typing import cast

from codetrials.workgraph.pipeline import WorkGraphArtifacts
from codetrials.workgraph.proof import WorkGraphProof, verify_workgraph_proof

REPORT_SECTIONS: tuple[str, ...] = (
    "executive_summary",
    "requirement_summary",
    "impact_analysis",
    "workgraph_overview",
    "simulation_summary",
    "node_routing",
    "guardrail_plan",
    "approval_plan",
    "execution_timeline",
    "node_results",
    "monitor_interventions",
    "node_verification",
    "retry_summary",
    "conflict_summary",
    "integration_summary",
    "release_gate_summary",
    "cost_summary",
    "incident_feedback",
    "playbook_candidate",
    "limitations",
    "proof_verification",
)

_LIMITATIONS = (
    "WorkGraph orchestrates and packages work; it does not auto-run agents, auto-merge PRs, or "
    "auto-deploy. Execution modes are confirm-gated.",
    "Every value is a bucket or category; there are no exact productivity or ROI claims.",
    "Sensitive nodes require human review; end-to-end autonomy is never claimed without evidence.",
    "Fixture and synthetic data are used for demos; production metrics are not fabricated.",
)


def _proof_status(proof: WorkGraphProof | None) -> str:
    if proof is None:
        return "no proof generated"
    return "VALID" if verify_workgraph_proof(proof) else "INVALID"


def _node_counts(artifacts: WorkGraphArtifacts) -> dict[str, int]:
    counts: dict[str, int] = {}
    for node in cast("list[dict[str, object]]",
                     artifacts.node_verification.get("node_verifications", [])):
        status = str(node.get("status"))
        counts[status] = counts.get(status, 0) + 1
    return counts


def _executive_summary(artifacts: WorkGraphArtifacts, proof: WorkGraphProof | None) -> str:
    req = artifacts.requirement
    counts = _node_counts(artifacts)
    verified = counts.get("node_verified", 0)
    total = sum(counts.values())
    return (
        f"WorkGraph for a {req.get('objective_category')} requirement in the "
        f"{req.get('risk_domain')} domain. {verified}/{total} nodes verified; graph status "
        f"{artifacts.graph_status}. Release gate: {artifacts.release_gate.get('decision')}. "
        f"Proof: {_proof_status(proof)}."
    )


def build_report_markdown(
    artifacts: WorkGraphArtifacts, proof: WorkGraphProof | None = None
) -> str:
    counts = _node_counts(artifacts)
    lines = ["# CodeTrials WorkGraph report", "", "## Executive summary", "",
             _executive_summary(artifacts, proof), "",
             "## Requirement summary", "",
             f"- Objective: {artifacts.requirement.get('objective_category')}",
             f"- Risk domain: {artifacts.requirement.get('risk_domain')}",
             f"- Complexity: {artifacts.requirement.get('complexity_bucket')}",
             "", "## WorkGraph overview", "",
             f"- Nodes: {len(cast('list[object]', artifacts.workgraph.get('nodes', [])))}",
             f"- Graph status: {artifacts.graph_status}",
             "", "## Simulation summary", "",
             f"- Cost: {artifacts.simulation.get('estimated_cost_bucket')}",
             f"- Risk: {artifacts.simulation.get('estimated_risk_bucket')}",
             f"- Review burden: {artifacts.simulation.get('estimated_review_burden_bucket')}",
             "", "## Node results", ""]
    for status, count in sorted(counts.items()):
        lines.append(f"- {status}: {count}")
    paused = len(cast("list[object]", artifacts.monitor_summary.get("paused_nodes", [])))
    incident_linked = len(cast("list[object]",
                               artifacts.incident_feedback.get("incident_linked_nodes", [])))
    lines += ["", "## Monitor & interventions", "",
              f"- Monitor decision: {artifacts.monitor_summary.get('graph_monitor_decision')}",
              f"- Paused nodes: {paused}",
              "", "## Integration summary", "",
              f"- Status: {artifacts.integration_verification.get('integration_status')}",
              "", "## Release gate", "",
              f"- Decision: {artifacts.release_gate.get('decision')}",
              "", "## Cost summary", "",
              f"- Estimated: {artifacts.cost.get('estimated_graph_cost_bucket')}",
              f"- Actual: {artifacts.cost.get('actual_graph_cost_bucket')}",
              "", "## Incident feedback", "",
              f"- Incident-linked nodes: {incident_linked}",
              "", "## Limitations", ""]
    lines += [f"- {item}" for item in _LIMITATIONS]
    lines += ["", "## Proof verification", "", f"- Status: {_proof_status(proof)}",
              f"- Proof id: {proof.proof_id if proof else 'n/a'}", "",
              "Public-safe report generated from local, aggregate artifacts. No production data."]
    return "\n".join(lines) + "\n"


def build_report_html(
    artifacts: WorkGraphArtifacts, proof: WorkGraphProof | None = None
) -> str:
    def esc(value: object) -> str:
        return html.escape(str(value))

    node_rows = "".join(
        f"<tr><td>{esc(status)}</td><td>{count}</td></tr>"
        for status, count in sorted(_node_counts(artifacts).items())
    ) or "<tr><td colspan='2'>none</td></tr>"
    limits = "".join(f"<li>{esc(item)}</li>" for item in _LIMITATIONS)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials WorkGraph report</title></head><body>"
        "<h1>CodeTrials WorkGraph report</h1>"
        f"<h2>Executive summary</h2><p>{esc(_executive_summary(artifacts, proof))}</p>"
        "<h2>Graph</h2><ul>"
        f"<li>Nodes: {len(cast('list[object]', artifacts.workgraph.get('nodes', [])))}</li>"
        f"<li>Status: {esc(artifacts.graph_status)}</li>"
        f"<li>Simulated risk: {esc(artifacts.simulation.get('estimated_risk_bucket'))}</li>"
        f"<li>Release gate: {esc(artifacts.release_gate.get('decision'))}</li></ul>"
        "<h2>Node results</h2><table border='1' cellpadding='6'><tr><th>Status</th>"
        f"<th>Count</th></tr>{node_rows}</table>"
        f"<h2>Limitations</h2><ul>{limits}</ul>"
        f"<h2>Proof verification</h2><p>Status: <strong>{esc(_proof_status(proof))}</strong></p>"
        "<p><em>Public-safe report from local artifacts. No individual is ranked.</em></p>"
        "</body></html>\n"
    )
