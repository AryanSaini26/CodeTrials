"""Integration branch / integration PR builder (Phase 18).

Builds an integration package from verified nodes. Only verified node outputs are included;
unresolved conflicts block integration. Produces an integration plan, integration verification, a
public-safe PR body, and a check-run payload.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.workgraph.common import make_id
from codetrials.workgraph.conflicts import ConflictReport
from codetrials.workgraph.graph import WorkGraph
from codetrials.workgraph.verify import VerificationResult


@dataclass(frozen=True, slots=True)
class IntegrationPlan:
    integration_id: str
    workgraph_id: str
    schema_version: str
    verified_nodes: tuple[str, ...]
    excluded_nodes: tuple[str, ...]
    blocked_by_conflicts: bool
    status: str
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "integration_id": self.integration_id,
            "workgraph_id": self.workgraph_id,
            "schema_version": self.schema_version,
            "verified_nodes": list(self.verified_nodes),
            "excluded_nodes": list(self.excluded_nodes),
            "blocked_by_conflicts": self.blocked_by_conflicts,
            "status": self.status,
            "reason_codes": list(self.reason_codes),
        }


@dataclass(frozen=True, slots=True)
class IntegrationVerification:
    verification_id: str
    workgraph_id: str
    schema_version: str
    integration_status: str
    checks: tuple[dict[str, object], ...]
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "verification_id": self.verification_id,
            "workgraph_id": self.workgraph_id,
            "schema_version": self.schema_version,
            "integration_status": self.integration_status,
            "checks": list(self.checks),
            "reason_codes": list(self.reason_codes),
        }


def plan_integration(
    graph: WorkGraph, verification: VerificationResult, conflicts: ConflictReport
) -> IntegrationPlan:
    verified = tuple(n.node_id for n in verification.node_verifications
                     if n.status in {"node_verified", "node_integrated"})
    excluded = tuple(n.node_id for n in verification.node_verifications
                     if n.status not in {"node_verified", "node_integrated"})
    blocked = conflicts.blocks_integration
    reason_codes: list[str] = []
    if blocked:
        reason_codes.append("WORKGRAPH_INTEGRATION_CONFLICT")
        status = "graph_integration_failed"
    elif excluded:
        status = "graph_partially_verified"
    else:
        status = "graph_integrating"
    return IntegrationPlan(
        integration_id=make_id("ctwgint", [graph.workgraph_id, verified]),
        workgraph_id=graph.workgraph_id,
        schema_version="1.0",
        verified_nodes=verified,
        excluded_nodes=excluded,
        blocked_by_conflicts=blocked,
        status=status,
        reason_codes=tuple(reason_codes),
    )


def verify_integration(plan: IntegrationPlan) -> IntegrationVerification:
    checks: list[dict[str, object]] = [
        {"check": "verified_nodes_present", "status": "pass" if plan.verified_nodes else "fail"},
        {"check": "no_blocking_conflicts",
         "status": "fail" if plan.blocked_by_conflicts else "pass"},
        {"check": "no_excluded_required_nodes",
         "status": "warn" if plan.excluded_nodes else "pass"},
    ]
    if plan.blocked_by_conflicts:
        status = "integration_failed"
    elif any(c["status"] == "warn" for c in checks):
        status = "integration_partial"
    else:
        status = "integration_passed"
    reason_codes = ("WORKGRAPH_INTEGRATION_CONFLICT",) if plan.blocked_by_conflicts else ()
    return IntegrationVerification(
        verification_id=make_id("ctwgintver", [plan.integration_id, status]),
        workgraph_id=plan.workgraph_id,
        schema_version="1.0",
        integration_status=status,
        checks=tuple(checks),
        reason_codes=reason_codes,
    )


def render_pr_body(plan: IntegrationPlan, verification: IntegrationVerification) -> str:
    return (
        "## CodeTrials WorkGraph integration\n\n"
        f"**Integration status:** {verification.integration_status}\n\n"
        f"- Verified nodes: {len(plan.verified_nodes)}\n"
        f"- Excluded nodes: {len(plan.excluded_nodes)}\n"
        f"- Blocked by conflicts: {plan.blocked_by_conflicts}\n\n"
        "Only verified node outputs are included; this body carries categories and buckets.\n\n"
        "Verify with:\n\n```bash\ncodetrials workgraph proof verify workgraph-proof.json\n```\n"
    )


def render_check_run(verification: IntegrationVerification) -> dict[str, object]:
    conclusion = {
        "integration_passed": "success",
        "integration_partial": "neutral",
        "integration_failed": "failure",
    }.get(verification.integration_status, "neutral")
    return {
        "name": "codetrials-workgraph-integration",
        "conclusion": conclusion,
        "integration_status": verification.integration_status,
        "checks": list(verification.checks),
    }


def build_integration_package(
    out_dir: Path, graph: WorkGraph, plan: IntegrationPlan,
    verification: IntegrationVerification, conflicts: ConflictReport,
) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)

    def _write_json(name: str, payload: object) -> None:
        (out_dir / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    _write_json("workgraph-summary.json", {"workgraph_id": graph.workgraph_id,
                                           "status": plan.status,
                                           "node_count": len(graph.nodes)})
    _write_json("verified-nodes.json", {"verified_nodes": list(plan.verified_nodes)})
    _write_json("conflicts.json", conflicts.to_dict())
    _write_json("integration-verification.json", verification.to_dict())
    _write_json("evidence-hashes.json",
                {"integration_id": plan.integration_id,
                 "verified_nodes": list(plan.verified_nodes)})
    _write_json("check-run.json", render_check_run(verification))
    (out_dir / "pr-body.md").write_text(render_pr_body(plan, verification), encoding="utf-8")
    (out_dir / "README.md").write_text(
        "# WorkGraph integration package\n\n"
        "Public-safe integration artifacts (categories, buckets, decisions, hashes only). "
        "Verify with `codetrials workgraph proof verify`.\n", encoding="utf-8")
    return out_dir


def explain_integration(plan: IntegrationPlan) -> str:
    return (
        f"Integration {plan.integration_id}: {plan.status}. {len(plan.verified_nodes)} verified, "
        f"{len(plan.excluded_nodes)} excluded; blocked {plan.blocked_by_conflicts}."
    )


def integration_plan_from_dict(raw: dict[str, object]) -> IntegrationPlan:
    return IntegrationPlan(
        integration_id=str(raw.get("integration_id", "")),
        workgraph_id=str(raw.get("workgraph_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        verified_nodes=tuple(str(x) for x in cast("list[object]", raw.get("verified_nodes", []))),
        excluded_nodes=tuple(str(x) for x in cast("list[object]", raw.get("excluded_nodes", []))),
        blocked_by_conflicts=bool(raw.get("blocked_by_conflicts", False)),
        status=str(raw.get("status", "graph_integrating")),
        reason_codes=tuple(str(x) for x in cast("list[object]", raw.get("reason_codes", []))),
    )


def integration_verification_from_dict(raw: dict[str, object]) -> IntegrationVerification:
    return IntegrationVerification(
        verification_id=str(raw.get("verification_id", "")),
        workgraph_id=str(raw.get("workgraph_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        integration_status=str(raw.get("integration_status", "integration_partial")),
        checks=tuple(cast("dict[str, object]", c)
                     for c in cast("list[object]", raw.get("checks", []))
                     if isinstance(c, dict)),
        reason_codes=tuple(str(x) for x in cast("list[object]", raw.get("reason_codes", []))),
    )
