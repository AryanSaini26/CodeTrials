"""WorkGraph pipeline orchestrator.

Runs the full WorkGraph flow from a requirement to a signed proof and returns every public-safe
artifact as a dict. Reused by the report, demo pack, CLI, and readiness so the flow is defined once.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from codetrials.workgraph.compiler import compile_workgraph
from codetrials.workgraph.conflicts import detect_conflicts
from codetrials.workgraph.cost import analyze_cost, check_budget
from codetrials.workgraph.evidence import build_evidence
from codetrials.workgraph.execute import run_workgraph
from codetrials.workgraph.graph import WorkGraph, validate_workgraph
from codetrials.workgraph.guardrails import plan_approvals, plan_guardrails
from codetrials.workgraph.impact import analyze_impact
from codetrials.workgraph.incident_feedback import build_incident_feedback
from codetrials.workgraph.integrate import plan_integration, verify_integration
from codetrials.workgraph.monitor import summarize_monitor
from codetrials.workgraph.proof import WorkGraphProof, build_workgraph_proof
from codetrials.workgraph.release_gate import run_release_gate
from codetrials.workgraph.requirement import Requirement, analyze_ambiguity, build_requirement
from codetrials.workgraph.retry import plan_retry
from codetrials.workgraph.routing import apply_routing, route_workgraph
from codetrials.workgraph.scheduler import build_execution_plan
from codetrials.workgraph.simulate import simulate_workgraph
from codetrials.workgraph.verify import verify_workgraph


@dataclass(frozen=True, slots=True)
class WorkGraphArtifacts:
    requirement: dict[str, object]
    ambiguity: dict[str, object]
    impact: dict[str, object]
    workgraph: dict[str, object]
    validation: dict[str, object]
    simulation: dict[str, object]
    routing: dict[str, object]
    guardrail_plan: dict[str, object]
    approval_plan: dict[str, object]
    execution_plan: dict[str, object]
    run: dict[str, object]
    monitor_summary: dict[str, object]
    node_verification: dict[str, object]
    retry_plan: dict[str, object]
    conflicts: dict[str, object]
    integration_plan: dict[str, object]
    integration_verification: dict[str, object]
    release_gate: dict[str, object]
    incident_feedback: dict[str, object]
    cost: dict[str, object]
    budget: dict[str, object]
    evidence: dict[str, object]
    graph_status: str

    def as_map(self) -> dict[str, dict[str, object]]:
        return {
            "requirement.json": self.requirement,
            "impact-analysis.json": self.impact,
            "workgraph.json": self.workgraph,
            "graph-validation.json": self.validation,
            "simulation.json": self.simulation,
            "node-routing.json": self.routing,
            "guardrail-plan.json": self.guardrail_plan,
            "approval-plan.json": self.approval_plan,
            "execution-plan.json": self.execution_plan,
            "monitor-summary.json": self.monitor_summary,
            "node-verification.json": self.node_verification,
            "conflicts.json": self.conflicts,
            "integration-plan.json": self.integration_plan,
            "integration-verification.json": self.integration_verification,
            "release-gate.json": self.release_gate,
            "incident-feedback.json": self.incident_feedback,
            "workgraph-cost.json": self.cost,
            "workgraph-evidence.json": self.evidence,
        }


def compile_from_text(
    text: str, *, source: str = "text", repo_ref_hash: str = ""
) -> tuple[Requirement, WorkGraph]:
    requirement = build_requirement(text, source=source, repo_ref_hash=repo_ref_hash)
    impact = analyze_impact(requirement)
    return requirement, compile_workgraph(requirement, impact).workgraph


def run_pipeline(
    requirement: Requirement, graph: WorkGraph, *,
    repo_root: Path | None = None, mode: str = "fixture",
) -> WorkGraphArtifacts:
    impact = analyze_impact(requirement)
    ambiguity = analyze_ambiguity(requirement)
    validation = validate_workgraph(graph)
    simulation = simulate_workgraph(graph)
    routing = route_workgraph(graph, repo_root)
    routed = apply_routing(graph, routing)
    guardrail_plan = plan_guardrails(routed)
    approval_plan = plan_approvals(routed)
    execution_plan = build_execution_plan(routed)
    run = run_workgraph(routed, routing, mode=mode)
    monitor_summary = summarize_monitor(routed, run)
    node_verification = verify_workgraph(routed, run)
    retry_plan = plan_retry(routed, run, node_verification, routing)
    conflicts = detect_conflicts(routed)
    integration_plan = plan_integration(routed, node_verification, conflicts)
    integration_verification = verify_integration(integration_plan)
    release_gate = run_release_gate(routed, integration_verification, simulation)
    incident_feedback = build_incident_feedback(routed)
    cost = analyze_cost(routed, run)
    budget = check_budget(cost)
    evidence = build_evidence(graph.workgraph_id, {
        "requirement": requirement.to_dict(),
        "impact_analysis": impact.to_dict(),
        "workgraph": graph.to_dict(),
        "simulation": simulation.to_dict(),
        "node_routing": routing.to_dict(),
        "guardrail_plan": guardrail_plan.to_dict(),
        "approval_plan": approval_plan.to_dict(),
        "execution_plan": execution_plan.to_dict(),
        "node_results": run.to_dict(),
        "monitor_summary": monitor_summary.to_dict(),
        "node_verification": node_verification.to_dict(),
        "retry_plan": retry_plan.to_dict(),
        "conflicts": conflicts.to_dict(),
        "integration_verification": integration_verification.to_dict(),
        "release_gate": release_gate.to_dict(),
    })

    return WorkGraphArtifacts(
        requirement=requirement.to_dict(),
        ambiguity=ambiguity.to_dict(),
        impact=impact.to_dict(),
        workgraph=graph.to_dict(),
        validation=validation.to_dict(),
        simulation=simulation.to_dict(),
        routing=routing.to_dict(),
        guardrail_plan=guardrail_plan.to_dict(),
        approval_plan=approval_plan.to_dict(),
        execution_plan=execution_plan.to_dict(),
        run=run.to_dict(),
        monitor_summary=monitor_summary.to_dict(),
        node_verification=node_verification.to_dict(),
        retry_plan=retry_plan.to_dict(),
        conflicts=conflicts.to_dict(),
        integration_plan=integration_plan.to_dict(),
        integration_verification=integration_verification.to_dict(),
        release_gate=release_gate.to_dict(),
        incident_feedback=incident_feedback.to_dict(),
        cost=cost.to_dict(),
        budget=budget.to_dict(),
        evidence=evidence.to_dict(),
        graph_status=str(node_verification.graph_status),
    )


def _graph_decision(artifacts: WorkGraphArtifacts) -> tuple[str, tuple[str, ...]]:
    release = str(artifacts.release_gate.get("decision"))
    integration = str(artifacts.integration_verification.get("integration_status"))
    if release == "release_blocked":
        return "graph_release_blocked", ("WORKGRAPH_RELEASE_GATE_BLOCKED",)
    if integration == "integration_failed":
        return "graph_integration_failed", ("WORKGRAPH_INTEGRATION_CONFLICT",)
    if release == "release_requires_approval":
        return "graph_approval_required", ("WORKGRAPH_HIGH_RISK_SCOPE",)
    if artifacts.graph_status == "graph_verified":
        return "graph_complete", ()
    return "graph_partially_verified", ()


def build_proof(artifacts: WorkGraphArtifacts) -> WorkGraphProof:
    decision, reason_codes = _graph_decision(artifacts)
    return build_workgraph_proof(
        requirement=artifacts.requirement,
        impact=artifacts.impact,
        workgraph=artifacts.workgraph,
        simulation=artifacts.simulation,
        routing=artifacts.routing,
        guardrail_plan=artifacts.guardrail_plan,
        approval_plan=artifacts.approval_plan,
        execution_plan=artifacts.execution_plan,
        node_results=artifacts.run,
        node_verification=artifacts.node_verification,
        integration_verification=artifacts.integration_verification,
        release_gate=artifacts.release_gate,
        evidence_bundle=artifacts.evidence,
        decision=decision,
        reason_codes=reason_codes,
    )
