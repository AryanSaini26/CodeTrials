"""Deterministic WorkGraph demo fixtures (Phase 35).

Generates public-safe, self-contained WorkGraph runs for named scenarios. Fixture outcomes are
injected into node output contracts to exercise verified, retry, monitor-pause, and conflict paths
without any external agent or API.
"""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.workgraph.graph import WorkGraph, WorkGraphNode
from codetrials.workgraph.pipeline import WorkGraphArtifacts, compile_from_text, run_pipeline
from codetrials.workgraph.requirement import Requirement

DEMO_SCENARIOS: tuple[str, ...] = (
    "billing-limits-workflow",
    "backend-feature-workflow",
    "fullstack-feature-workflow",
    "database-migration-workflow",
    "security-fix-workflow",
    "auth-human-required",
    "payment-release-gated",
    "node-retry-workflow",
    "monitor-pause-workflow",
    "integration-conflict-workflow",
    "playbook-compile-workflow",
    "playbook-reuse-workflow",
)

_SCENARIO_TEXT: dict[str, str] = {
    "billing-limits-workflow":
        "Add organization-level billing usage limits with audit logs and an admin UI",
    "backend-feature-workflow":
        "Implement a new backend API endpoint to list widgets",
    "fullstack-feature-workflow":
        "Build a fullstack dashboard feature with backend API and frontend UI",
    "database-migration-workflow":
        "Migrate the accounts table schema and backfill data",
    "security-fix-workflow":
        "Fix a security vulnerability where tokens leak through logs",
    "auth-human-required":
        "Change the authentication session handling and permissions",
    "payment-release-gated":
        "Add a new billing charge flow with invoice generation",
    "node-retry-workflow":
        "Implement a backend API endpoint to list widgets",
    "monitor-pause-workflow":
        "Implement a backend API endpoint to update widgets",
    "integration-conflict-workflow":
        "Build a fullstack dashboard feature with backend API and frontend UI",
    "playbook-compile-workflow":
        "Update the getting started documentation and changelog",
    "playbook-reuse-workflow":
        "Update the contributor documentation guide",
}


def _inject(graph: WorkGraph, node_type: str, outcome: str) -> WorkGraph:
    updated: list[WorkGraphNode] = []
    for node in graph.nodes:
        if node.node_type == node_type:
            output = dict(node.output_contract)
            output["fixture_outcome"] = outcome
            updated.append(WorkGraphNode(
                node_id=node.node_id, node_type=node.node_type, task_category=node.task_category,
                risk_domain=node.risk_domain, description_hash=node.description_hash,
                input_contract=node.input_contract, output_contract=output,
                verification_contract=node.verification_contract,
                preferred_agent=node.preferred_agent, fallback_agent=node.fallback_agent,
                guardrail_profile=node.guardrail_profile, dependencies=node.dependencies,
                retry_policy=node.retry_policy, budget=node.budget, status=node.status))
        else:
            updated.append(node)
    return WorkGraph(
        workgraph_id=graph.workgraph_id, schema_version=graph.schema_version,
        requirement_id=graph.requirement_id, repo_ref_hash=graph.repo_ref_hash,
        nodes=tuple(updated), edges=graph.edges, global_guardrails=graph.global_guardrails,
        budgets=graph.budgets, approval_requirements=graph.approval_requirements,
        created_at=graph.created_at, status=graph.status,
    )


def _inject_conflict(graph: WorkGraph) -> WorkGraph:
    """Declare a high-severity conflict between two nodes to exercise the conflict path."""
    frontend = next((n for n in graph.nodes if n.node_type == "frontend_ui"), None)
    backend = next((n for n in graph.nodes if n.node_type == "backend_api"), None)
    if frontend is None or backend is None:
        return graph
    updated: list[WorkGraphNode] = []
    for node in graph.nodes:
        if node.node_id == frontend.node_id:
            output = dict(node.output_contract)
            output["conflicts_with"] = [backend.node_id]
            updated.append(WorkGraphNode(
                node_id=node.node_id, node_type=node.node_type, task_category=node.task_category,
                risk_domain=node.risk_domain, description_hash=node.description_hash,
                input_contract=node.input_contract, output_contract=output,
                verification_contract=node.verification_contract,
                preferred_agent=node.preferred_agent, fallback_agent=node.fallback_agent,
                guardrail_profile=node.guardrail_profile, dependencies=node.dependencies,
                retry_policy=node.retry_policy, budget=node.budget, status=node.status))
        else:
            updated.append(node)
    return WorkGraph(
        workgraph_id=graph.workgraph_id, schema_version=graph.schema_version,
        requirement_id=graph.requirement_id, repo_ref_hash=graph.repo_ref_hash,
        nodes=tuple(updated), edges=graph.edges, global_guardrails=graph.global_guardrails,
        budgets=graph.budgets, approval_requirements=graph.approval_requirements,
        created_at=graph.created_at, status=graph.status,
    )


@dataclass(frozen=True, slots=True)
class DemoFixture:
    scenario: str
    requirement: Requirement
    graph: WorkGraph
    artifacts: WorkGraphArtifacts

    def to_dict(self) -> dict[str, object]:
        return {
            "scenario": self.scenario,
            "requirement": self.requirement.to_dict(),
            "workgraph": self.graph.to_dict(),
            "graph_status": self.artifacts.graph_status,
        }


def build_demo_fixture(scenario: str) -> DemoFixture:
    if scenario not in DEMO_SCENARIOS:
        raise ValueError(f"unknown scenario: {scenario}")
    requirement, graph = compile_from_text(_SCENARIO_TEXT[scenario], source="fixture",
                                            repo_ref_hash="demo")
    if scenario == "node-retry-workflow":
        graph = _inject(graph, "test_generation", "fail")
    elif scenario == "monitor-pause-workflow":
        graph = _inject(graph, "backend_api", "pause")
    elif scenario == "integration-conflict-workflow":
        graph = _inject_conflict(graph)
    artifacts = run_pipeline(requirement, graph)
    return DemoFixture(scenario=scenario, requirement=requirement, graph=graph,
                       artifacts=artifacts)


def create_demo_fixture(repo_root: object, scenario: str) -> DemoFixture:
    from pathlib import Path

    from codetrials.workgraph.store import save_record

    fixture = build_demo_fixture(scenario)
    if isinstance(repo_root, Path):
        save_record(repo_root, "demo-fixtures", scenario, fixture.to_dict())
    return fixture


def list_demo_fixtures() -> tuple[str, ...]:
    return DEMO_SCENARIOS
