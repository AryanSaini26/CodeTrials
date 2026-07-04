"""Requirement-to-WorkGraph compiler (Phase 7).

Compiles a structured requirement plus impact analysis into a dependency-aware WorkGraph using
deterministic templates (never a single LLM prompt). Security/payment/auth requirements select
templates with human review and strict guardrails; unknown requirements compile conservatively.
"""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.workgraph.graph import WorkGraph, WorkGraphNode
from codetrials.workgraph.impact import ImpactAnalysis
from codetrials.workgraph.requirement import Requirement
from codetrials.workgraph.templates import instantiate_template

# Map (objective, risk) to a template name.
_TEMPLATE_BY_RISK: dict[str, str] = {
    "security": "security-fix",
    "auth": "auth-change",
    "payment": "payment-change",
    "data": "database-migration",
}
_TEMPLATE_BY_OBJECTIVE: dict[str, str] = {
    "documentation": "documentation-update",
    "bugfix": "bugfix",
    "refactor": "safe-refactor",
    "migration": "database-migration",
    "security_fix": "security-fix",
}


@dataclass(frozen=True, slots=True)
class CompileResult:
    workgraph: WorkGraph
    template_name: str
    conservative: bool
    notes: tuple[str, ...]


def _choose_template(requirement: Requirement, impact: ImpactAnalysis) -> tuple[str, bool]:
    if requirement.risk_domain in _TEMPLATE_BY_RISK:
        return _TEMPLATE_BY_RISK[requirement.risk_domain], False
    if requirement.objective_category == "security_fix":
        return "security-fix", False
    if requirement.objective_category in _TEMPLATE_BY_OBJECTIVE:
        return _TEMPLATE_BY_OBJECTIVE[requirement.objective_category], False
    if requirement.objective_category == "feature":
        has_frontend = "frontend" in impact.affected_domains
        has_backend = "backend" in impact.affected_domains
        if has_frontend and has_backend:
            return "fullstack-feature", False
        if has_frontend:
            return "frontend-feature", False
        return "backend-feature", False
    # Unknown objective: conservative backend-feature template (still gets pr_firewall + tests).
    return "backend-feature", True


def compile_workgraph(requirement: Requirement, impact: ImpactAnalysis) -> CompileResult:
    template_name, conservative = _choose_template(requirement, impact)
    graph = instantiate_template(
        template_name,
        requirement_id=requirement.requirement_id,
        risk_domain=requirement.risk_domain,
        repo_ref_hash=requirement.repo_ref_hash,
        intent_hash=requirement.intent_hash,
    )
    graph = _apply_impact_guardrails(graph, impact)
    notes: list[str] = [f"template={template_name}"]
    if conservative:
        notes.append("unknown objective compiled conservatively")
    if impact.required_approvals:
        notes.append(f"impact requires approvals: {', '.join(impact.required_approvals)}")
    return CompileResult(
        workgraph=graph, template_name=template_name, conservative=conservative,
        notes=tuple(notes),
    )


def _apply_impact_guardrails(graph: WorkGraph, impact: ImpactAnalysis) -> WorkGraph:
    """Elevate node guardrails for sensitive domains flagged by impact analysis."""
    if not impact.sensitive_domains and "human_required" not in impact.required_guardrails:
        return graph
    elevated: list[WorkGraphNode] = []
    for node in graph.nodes:
        profile = node.guardrail_profile
        if node.node_type in impact.sensitive_domains and profile == "standard":
            profile = "human_required"
        elevated.append(WorkGraphNode(
            node_id=node.node_id, node_type=node.node_type, task_category=node.task_category,
            risk_domain=node.risk_domain, description_hash=node.description_hash,
            input_contract=node.input_contract, output_contract=node.output_contract,
            verification_contract=node.verification_contract, preferred_agent=node.preferred_agent,
            fallback_agent=node.fallback_agent, guardrail_profile=profile,
            dependencies=node.dependencies, retry_policy=node.retry_policy, budget=node.budget,
            status=node.status,
        ))
    approvals = tuple(dict.fromkeys((*graph.approval_requirements, *impact.required_approvals)))
    guardrails = tuple(dict.fromkeys((*graph.global_guardrails, *impact.required_guardrails)))
    return WorkGraph(
        workgraph_id=graph.workgraph_id, schema_version=graph.schema_version,
        requirement_id=graph.requirement_id, repo_ref_hash=graph.repo_ref_hash,
        nodes=tuple(elevated), edges=graph.edges, global_guardrails=guardrails,
        budgets=graph.budgets, approval_requirements=approvals, created_at=graph.created_at,
        status=graph.status,
    )


def explain_compile(result: CompileResult) -> str:
    return (
        f"Compiled {result.workgraph.workgraph_id} from template '{result.template_name}' "
        f"({len(result.workgraph.nodes)} nodes). Notes: {', '.join(result.notes)}."
    )
