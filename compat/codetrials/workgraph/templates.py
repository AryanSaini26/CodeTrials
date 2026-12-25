"""WorkGraph templates (Phase 8).

Reusable, deterministic graph templates for common engineering workflows. Each template is a list of
node specs (node type, guardrail profile, dependency node types, and verification contracts).
Sensitive templates include strict guardrails and human review. Templates instantiate into valid
WorkGraphs.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from codetrials.workgraph.common import hash_obj
from codetrials.workgraph.graph import WorkGraph, WorkGraphEdge, WorkGraphNode, make_workgraph_id
from codetrials.workgraph.reasons import task_category_for


@dataclass(frozen=True, slots=True)
class NodeSpec:
    node_type: str
    guardrail_profile: str
    depends_on_types: tuple[str, ...]
    verification: tuple[str, ...]


def _spec(node_type: str, guardrail: str, deps: tuple[str, ...],
          verification: tuple[str, ...]) -> NodeSpec:
    return NodeSpec(node_type, guardrail, deps, verification)


_REQ = _spec("requirements", "standard", (), ("docs_check",))
_ARCH = _spec("architecture", "standard", ("requirements",), ("docs_check",))
_TESTS = _spec("test_generation", "pr_firewall", ("backend_api",), ("unit_tests",))
_DOCS = _spec("documentation", "standard", ("requirements",), ("docs_check",))
_INTEGRATION = _spec("integration", "workgraph_integration_required",
                     ("test_generation",), ("integration_tests", "policy_gate"))
_RELEASE = _spec("release_assurance", "release_assurance_required",
                 ("integration",), ("release_precheck",))
_HUMAN = _spec("human_review", "human_required", ("requirements",), ("human_review",))

TEMPLATES: dict[str, tuple[NodeSpec, ...]] = {
    "backend-feature": (
        _REQ, _ARCH,
        _spec("data_model", "pr_firewall", ("architecture",), ("data_migration_check",)),
        _spec("backend_api", "pr_firewall", ("data_model",), ("unit_tests", "typecheck")),
        _TESTS, _DOCS, _INTEGRATION,
    ),
    "frontend-feature": (
        _REQ, _ARCH,
        _spec("frontend_ui", "pr_firewall", ("architecture",), ("unit_tests", "lint")),
        _spec("test_generation", "pr_firewall", ("frontend_ui",), ("unit_tests",)),
        _DOCS, _INTEGRATION,
    ),
    "fullstack-feature": (
        _REQ, _ARCH,
        _spec("data_model", "pr_firewall", ("architecture",), ("data_migration_check",)),
        _spec("backend_api", "pr_firewall", ("data_model",), ("unit_tests", "typecheck")),
        _spec("frontend_ui", "pr_firewall", ("backend_api",), ("unit_tests", "lint")),
        _TESTS, _DOCS, _INTEGRATION, _RELEASE,
    ),
    "bugfix": (
        _REQ,
        _spec("backend_api", "pr_firewall", ("requirements",), ("unit_tests",)),
        _spec("test_generation", "pr_firewall", ("backend_api",), ("unit_tests",)),
        _INTEGRATION,
    ),
    "safe-refactor": (
        _REQ,
        _spec("backend_api", "pr_firewall", ("requirements",), ("unit_tests", "typecheck")),
        _spec("test_generation", "pr_firewall", ("backend_api",), ("unit_tests",)),
        _INTEGRATION,
    ),
    "dependency-update": (
        _REQ,
        _spec("dependency_update", "pr_firewall", ("requirements",), ("unit_tests",)),
        _spec("security_validation", "appsec_validation_required",
              ("dependency_update",), ("security_validation",)),
        _INTEGRATION,
    ),
    "security-fix": (
        _REQ, _HUMAN,
        _spec("security_validation", "appsec_validation_required",
              ("requirements",), ("security_validation", "appsec_validation")),
        _spec("backend_api", "appsec_validation_required",
              ("security_validation",), ("unit_tests",)),
        _spec("test_generation", "pr_firewall", ("backend_api",), ("unit_tests",)),
        _INTEGRATION, _RELEASE,
    ),
    "database-migration": (
        _REQ, _ARCH,
        _spec("data_model", "release_assurance_required", ("architecture",),
              ("data_migration_check",)),
        _spec("database_migration", "release_assurance_required", ("data_model",),
              ("data_migration_check", "policy_gate")),
        _TESTS, _INTEGRATION, _RELEASE,
    ),
    "auth-change": (
        _REQ, _HUMAN,
        _spec("security_validation", "appsec_validation_required",
              ("requirements",), ("security_validation",)),
        _spec("backend_api", "human_required", ("security_validation",), ("unit_tests",)),
        _TESTS, _INTEGRATION, _RELEASE,
    ),
    "payment-change": (
        _REQ, _HUMAN,
        _spec("security_validation", "appsec_validation_required",
              ("requirements",), ("security_validation",)),
        _spec("backend_api", "human_required", ("security_validation",), ("unit_tests",)),
        _spec("frontend_ui", "pr_firewall", ("backend_api",), ("unit_tests",)),
        _TESTS, _INTEGRATION, _RELEASE,
    ),
    "documentation-update": (
        _REQ, _DOCS,
    ),
    "test-generation": (
        _REQ,
        _spec("test_generation", "pr_firewall", ("requirements",), ("unit_tests",)),
        _INTEGRATION,
    ),
    "incident-fix-forward": (
        _REQ, _HUMAN,
        _spec("incident_sensitive", "incident_sensitive", ("requirements",),
              ("policy_gate", "release_precheck")),
        _spec("backend_api", "pr_firewall", ("incident_sensitive",), ("unit_tests",)),
        _TESTS, _INTEGRATION, _RELEASE,
    ),
}


def list_templates() -> tuple[str, ...]:
    return tuple(sorted(TEMPLATES))


def show_template(name: str) -> tuple[NodeSpec, ...]:
    if name not in TEMPLATES:
        raise ValueError(f"unknown template: {name}")
    return TEMPLATES[name]


def _node_id(node_type: str) -> str:
    return f"node_{node_type}"


def instantiate_template(
    name: str, *, requirement_id: str, risk_domain: str, repo_ref_hash: str,
    intent_hash: str = "",
) -> WorkGraph:
    specs = show_template(name)
    present = {s.node_type for s in specs}
    nodes: list[WorkGraphNode] = []
    edges: list[WorkGraphEdge] = []
    for spec in specs:
        deps = tuple(_node_id(t) for t in spec.depends_on_types if t in present)
        node = WorkGraphNode(
            node_id=_node_id(spec.node_type),
            node_type=spec.node_type,
            task_category=task_category_for(spec.node_type),
            risk_domain=risk_domain,
            description_hash=hash_obj([name, spec.node_type, intent_hash]),
            input_contract={"depends_on": list(deps)},
            output_contract={"produces": spec.node_type},
            verification_contract={"required": list(spec.verification)},
            guardrail_profile=spec.guardrail_profile,
            dependencies=deps,
            retry_policy={"max_attempts": 2 if spec.guardrail_profile != "human_required" else 1},
            budget={"cost_bucket": "low"},
            status="node_ready",
        )
        nodes.append(node)
        for dep in deps:
            edges.append(WorkGraphEdge(dep, node.node_id, "depends_on"))

    global_guardrails = sorted({s.guardrail_profile for s in specs
                                if s.guardrail_profile != "standard"})
    approvals = ["human_review"] if any(s.node_type == "human_review" for s in specs) else []
    if any(s.guardrail_profile == "release_assurance_required" for s in specs):
        global_guardrails.append("workgraph_release_gate_required")

    node_tuple = tuple(nodes)
    return WorkGraph(
        workgraph_id=make_workgraph_id(requirement_id, node_tuple),
        schema_version="1.0",
        requirement_id=requirement_id,
        repo_ref_hash=repo_ref_hash,
        nodes=node_tuple,
        edges=tuple(edges),
        global_guardrails=tuple(dict.fromkeys(global_guardrails)),
        budgets={"cost_bucket": "medium", "max_retries": 3},
        approval_requirements=tuple(approvals),
        created_at=datetime.now(UTC).isoformat(),
        status="graph_draft",
    )


def template_to_dict(name: str) -> dict[str, object]:
    specs = show_template(name)
    return {
        "name": name,
        "nodes": [
            {"node_type": s.node_type, "guardrail_profile": s.guardrail_profile,
             "depends_on_types": list(s.depends_on_types), "verification": list(s.verification)}
            for s in specs
        ],
    }


def all_templates_public() -> list[dict[str, object]]:
    return [template_to_dict(name) for name in list_templates()]
