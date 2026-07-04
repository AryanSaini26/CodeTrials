"""Node verification contracts (Phase 15).

Verifies each node against its declared verification contract. Verified run outcomes pass their
contracts; failed/paused outcomes mark the node retry-required; human-required nodes are represented
as a required state. Reuses existing verification vocabulary (unit tests, lint, typecheck, AppSec,
policy gates).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.workgraph.common import make_id
from codetrials.workgraph.execute import RunResult
from codetrials.workgraph.graph import WorkGraph


@dataclass(frozen=True, slots=True)
class NodeVerification:
    node_id: str
    node_type: str
    required_contracts: tuple[str, ...]
    status: str
    failed_contracts: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "node_id": self.node_id,
            "node_type": self.node_type,
            "required_contracts": list(self.required_contracts),
            "status": self.status,
            "failed_contracts": list(self.failed_contracts),
        }


@dataclass(frozen=True, slots=True)
class VerificationResult:
    verification_id: str
    workgraph_id: str
    schema_version: str
    node_verifications: tuple[NodeVerification, ...]
    graph_status: str
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "verification_id": self.verification_id,
            "workgraph_id": self.workgraph_id,
            "schema_version": self.schema_version,
            "node_verifications": [n.to_dict() for n in self.node_verifications],
            "graph_status": self.graph_status,
            "reason_codes": list(self.reason_codes),
        }

    def node(self, node_id: str) -> NodeVerification | None:
        for n in self.node_verifications:
            if n.node_id == node_id:
                return n
        return None


def _contracts(node_output: dict[str, object]) -> tuple[str, ...]:
    required = node_output.get("required", [])
    if isinstance(required, list):
        return tuple(str(x) for x in cast("list[object]", required))
    return ()


def verify_workgraph(graph: WorkGraph, run: RunResult) -> VerificationResult:
    node_verifications: list[NodeVerification] = []
    reason_codes: set[str] = set()
    statuses: set[str] = set()

    for node in graph.nodes:
        contracts = _contracts(node.verification_contract)
        result = run.node_result(node.node_id)
        run_status = result.status if result else "node_ready"
        if run_status == "node_verified":
            status, failed = "node_verified", ()
        elif run_status == "node_human_required":
            status, failed = "node_human_required", ()
        elif run_status == "node_blocked":
            status, failed = "node_blocked", ()
            reason_codes.add("WORKGRAPH_NODE_DEPENDENCY_BLOCKED")
        elif run_status in {"node_failed", "node_paused"}:
            status, failed = "node_retry_required", contracts
            reason_codes.add("WORKGRAPH_NODE_VERIFICATION_FAILED")
        else:
            status, failed = "node_ready", ()
        node_verifications.append(NodeVerification(
            node_id=node.node_id, node_type=node.node_type, required_contracts=contracts,
            status=status, failed_contracts=failed))
        statuses.add(status)

    if "node_retry_required" in statuses:
        graph_status = "graph_partially_verified"
    elif statuses and statuses <= {"node_verified", "node_human_required", "node_integrated"}:
        graph_status = "graph_verified"
    else:
        graph_status = "graph_partially_verified"

    return VerificationResult(
        verification_id=make_id("ctwgverify", [graph.workgraph_id, run.run_id]),
        workgraph_id=graph.workgraph_id,
        schema_version="1.0",
        node_verifications=tuple(node_verifications),
        graph_status=graph_status,
        reason_codes=tuple(sorted(reason_codes)),
    )


def explain_verification(result: VerificationResult) -> str:
    verified = sum(1 for n in result.node_verifications if n.status == "node_verified")
    retry = sum(1 for n in result.node_verifications if n.status == "node_retry_required")
    return (
        f"Verification {result.verification_id}: {result.graph_status}. "
        f"{verified}/{len(result.node_verifications)} verified, {retry} retry-required."
    )


def verification_from_dict(raw: dict[str, object]) -> VerificationResult:
    verifications: list[NodeVerification] = []
    for n in cast("list[object]", raw.get("node_verifications", [])):
        if not isinstance(n, dict):
            continue
        nd = cast("dict[str, object]", n)
        verifications.append(NodeVerification(
            node_id=str(nd.get("node_id", "")),
            node_type=str(nd.get("node_type", "unknown")),
            required_contracts=tuple(str(x) for x in cast("list[object]",
                                                          nd.get("required_contracts", []))),
            status=str(nd.get("status", "node_ready")),
            failed_contracts=tuple(str(x) for x in cast("list[object]",
                                                        nd.get("failed_contracts", []))),
        ))
    return VerificationResult(
        verification_id=str(raw.get("verification_id", "")),
        workgraph_id=str(raw.get("workgraph_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        node_verifications=tuple(verifications),
        graph_status=str(raw.get("graph_status", "graph_partially_verified")),
        reason_codes=tuple(str(x) for x in cast("list[object]", raw.get("reason_codes", []))),
    )
