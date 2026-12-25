"""Guardrail and approval planner (Phase 11).

Plans graph-level and node-level guardrails and approvals, mapping WorkGraph guardrail profiles to
the existing subsystems (PR Firewall, Kernel, Context Firewall, AppSec, Remediation, Release
Assurance, incident-sensitive policy, FinOps budgets, CODEOWNERS, human review).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.workgraph.common import make_id
from codetrials.workgraph.graph import WorkGraph

_GUARDRAIL_SUBSYSTEMS: dict[str, str] = {
    "standard": "baseline checks",
    "pr_firewall": "PR Firewall",
    "kernel_required": "Agent Execution Kernel",
    "context_firewall_required": "Context Firewall",
    "appsec_validation_required": "AppSec Digital Twin validation",
    "remediation_verification_required": "Verified Remediation Factory",
    "release_assurance_required": "Release Assurance",
    "incident_sensitive": "Incident-sensitive policy",
    "human_required": "Human review",
    "shadow_only": "Shadow mode",
    "blocked": "Blocked",
    "workgraph_integration_required": "WorkGraph integration verification",
    "workgraph_release_gate_required": "WorkGraph release gate",
    "workgraph_playbook_candidate": "Playbook candidate review",
}
_APPROVAL_PROFILES = frozenset({"human_required", "incident_sensitive", "blocked"})


@dataclass(frozen=True, slots=True)
class GuardrailPlan:
    plan_id: str
    workgraph_id: str
    schema_version: str
    global_guardrails: tuple[str, ...]
    node_guardrails: tuple[dict[str, object], ...]
    subsystems: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "plan_id": self.plan_id,
            "workgraph_id": self.workgraph_id,
            "schema_version": self.schema_version,
            "global_guardrails": list(self.global_guardrails),
            "node_guardrails": list(self.node_guardrails),
            "subsystems": list(self.subsystems),
        }


@dataclass(frozen=True, slots=True)
class ApprovalPlan:
    plan_id: str
    workgraph_id: str
    schema_version: str
    approvals: tuple[dict[str, object], ...]
    budget_approval_required: bool
    release_assurance_required: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "plan_id": self.plan_id,
            "workgraph_id": self.workgraph_id,
            "schema_version": self.schema_version,
            "approvals": list(self.approvals),
            "budget_approval_required": self.budget_approval_required,
            "release_assurance_required": self.release_assurance_required,
        }


def plan_guardrails(graph: WorkGraph) -> GuardrailPlan:
    node_guardrails: tuple[dict[str, object], ...] = tuple(
        {"node_id": n.node_id, "node_type": n.node_type,
         "guardrail_profile": n.guardrail_profile,
         "subsystem": _GUARDRAIL_SUBSYSTEMS.get(n.guardrail_profile, "baseline checks")}
        for n in graph.nodes
    )
    subsystems = tuple(dict.fromkeys(
        _GUARDRAIL_SUBSYSTEMS.get(n.guardrail_profile, "baseline checks") for n in graph.nodes))
    return GuardrailPlan(
        plan_id=make_id("ctwgguard", [graph.workgraph_id, [n.node_id for n in graph.nodes]]),
        workgraph_id=graph.workgraph_id,
        schema_version="1.0",
        global_guardrails=graph.global_guardrails,
        node_guardrails=node_guardrails,
        subsystems=subsystems,
    )


def plan_approvals(graph: WorkGraph) -> ApprovalPlan:
    approvals: list[dict[str, object]] = []
    for node in graph.nodes:
        if node.guardrail_profile in _APPROVAL_PROFILES or node.node_type == "human_review":
            approvals.append({
                "node_id": node.node_id, "node_type": node.node_type,
                "approval_category": "human_review",
                "reason": "sensitive node or human-required guardrail",
            })
    budget = graph.budgets
    budget_required = str(budget.get("cost_bucket", "low")) == "high"
    release_required = ("workgraph_release_gate_required" in graph.global_guardrails
                        or "release_assurance_required" in graph.global_guardrails)
    if budget_required:
        approvals.append({"node_id": "graph", "node_type": "budget",
                          "approval_category": "budget_approval",
                          "reason": "estimated cost bucket is high"})
    if release_required:
        approvals.append({"node_id": "graph", "node_type": "release",
                          "approval_category": "release_assurance",
                          "reason": "graph requires release assurance"})
    return ApprovalPlan(
        plan_id=make_id("ctwgapprove", [graph.workgraph_id, len(approvals)]),
        workgraph_id=graph.workgraph_id,
        schema_version="1.0",
        approvals=tuple(approvals),
        budget_approval_required=budget_required,
        release_assurance_required=release_required,
    )


def explain_guardrails(plan: GuardrailPlan) -> str:
    return (
        f"Guardrail plan {plan.plan_id}: {len(plan.node_guardrails)} node guardrails across "
        f"subsystems {', '.join(plan.subsystems)}."
    )


def explain_approvals(plan: ApprovalPlan) -> str:
    return (
        f"Approval plan {plan.plan_id}: {len(plan.approvals)} approvals; budget approval "
        f"{plan.budget_approval_required}; release assurance {plan.release_assurance_required}."
    )


def guardrail_plan_from_dict(raw: dict[str, object]) -> GuardrailPlan:
    return GuardrailPlan(
        plan_id=str(raw.get("plan_id", "")),
        workgraph_id=str(raw.get("workgraph_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        global_guardrails=tuple(str(x) for x in cast("list[object]",
                                                     raw.get("global_guardrails", []))),
        node_guardrails=tuple(cast("dict[str, object]", n)
                              for n in cast("list[object]", raw.get("node_guardrails", []))
                              if isinstance(n, dict)),
        subsystems=tuple(str(x) for x in cast("list[object]", raw.get("subsystems", []))),
    )


def approval_plan_from_dict(raw: dict[str, object]) -> ApprovalPlan:
    return ApprovalPlan(
        plan_id=str(raw.get("plan_id", "")),
        workgraph_id=str(raw.get("workgraph_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        approvals=tuple(cast("dict[str, object]", a)
                        for a in cast("list[object]", raw.get("approvals", []))
                        if isinstance(a, dict)),
        budget_approval_required=bool(raw.get("budget_approval_required", False)),
        release_assurance_required=bool(raw.get("release_assurance_required", False)),
    )
