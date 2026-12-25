"""Conflict and dependency manager (Phase 17).

Detects conflicts between node outputs before integration. Because WorkGraph never inspects raw
diffs, conflicts are detected structurally (nodes producing the same output category) and from
deterministic fixture hints (``output_contract['conflicts_with']``). Unknown semantic conflicts are
represented conservatively.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.workgraph.common import make_id
from codetrials.workgraph.graph import WorkGraph

# Map a node type to the conflict category it most naturally produces.
_CONFLICT_CATEGORY: dict[str, str] = {
    "backend_api": "api_contract_conflict",
    "frontend_ui": "file_conflict",
    "data_model": "schema_conflict",
    "database_migration": "migration_conflict",
    "test_generation": "test_conflict",
    "integration_test": "test_conflict",
    "dependency_update": "dependency_conflict",
    "ci_update": "configuration_conflict",
    "documentation": "file_conflict",
}


@dataclass(frozen=True, slots=True)
class Conflict:
    conflict_category: str
    node_a: str
    node_b: str
    severity: str

    def to_dict(self) -> dict[str, object]:
        return {
            "conflict_category": self.conflict_category,
            "node_a": self.node_a,
            "node_b": self.node_b,
            "severity": self.severity,
        }


@dataclass(frozen=True, slots=True)
class ConflictReport:
    conflicts_id: str
    workgraph_id: str
    schema_version: str
    conflicts: tuple[Conflict, ...]
    blocks_integration: bool
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "conflicts_id": self.conflicts_id,
            "workgraph_id": self.workgraph_id,
            "schema_version": self.schema_version,
            "conflicts": [c.to_dict() for c in self.conflicts],
            "blocks_integration": self.blocks_integration,
            "reason_codes": list(self.reason_codes),
        }


def detect_conflicts(graph: WorkGraph) -> ConflictReport:
    conflicts: list[Conflict] = []

    # Structural: two nodes of the same conflict-prone type produce the same output category.
    by_category: dict[str, list[str]] = {}
    for node in graph.nodes:
        category = _CONFLICT_CATEGORY.get(node.node_type)
        if category:
            by_category.setdefault(category, []).append(node.node_id)
    for category, node_ids in by_category.items():
        for i in range(len(node_ids)):
            for j in range(i + 1, len(node_ids)):
                conflicts.append(Conflict(category, node_ids[i], node_ids[j], "medium"))

    # Fixture hint: explicit conflicts declared on a node's output contract.
    for node in graph.nodes:
        declared = node.output_contract.get("conflicts_with", [])
        if isinstance(declared, list):
            for other in cast("list[object]", declared):
                other_id = str(other)
                if graph.node(other_id) is not None:
                    category = _CONFLICT_CATEGORY.get(node.node_type, "semantic_conflict_unknown")
                    conflicts.append(Conflict(category, node.node_id, other_id, "high"))

    # Deduplicate unordered pairs.
    seen: set[tuple[str, str, str]] = set()
    unique: list[Conflict] = []
    for conflict in conflicts:
        pair = sorted((conflict.node_a, conflict.node_b))
        key: tuple[str, str, str] = (conflict.conflict_category, pair[0], pair[1])
        if key in seen:
            continue
        seen.add(key)
        unique.append(conflict)

    blocks = any(c.severity == "high" for c in unique)
    reason_codes = ("WORKGRAPH_INTEGRATION_CONFLICT",) if blocks else ()
    return ConflictReport(
        conflicts_id=make_id("ctwgconf", [graph.workgraph_id, [c.to_dict() for c in unique]]),
        workgraph_id=graph.workgraph_id,
        schema_version="1.0",
        conflicts=tuple(unique),
        blocks_integration=blocks,
        reason_codes=reason_codes,
    )


def resolve_plan(report: ConflictReport) -> dict[str, object]:
    steps: list[dict[str, object]] = []
    for conflict in report.conflicts:
        steps.append({
            "conflict_category": conflict.conflict_category,
            "nodes": [conflict.node_a, conflict.node_b],
            "recommended_action": ("sequence_nodes" if conflict.conflict_category
                                   in {"file_conflict", "migration_conflict"}
                                   else "human_review" if conflict.severity == "high"
                                   else "re_verify_contract"),
        })
    return {
        "conflicts_id": report.conflicts_id,
        "resolution_steps": steps,
        "note": "Resolution steps are structural recommendations; no raw diffs are read.",
    }


def explain_conflicts(report: ConflictReport) -> str:
    return (
        f"Conflicts {report.conflicts_id}: {len(report.conflicts)} detected; blocks integration "
        f"{report.blocks_integration}."
    )


def conflicts_from_dict(raw: dict[str, object]) -> ConflictReport:
    conflicts: list[Conflict] = []
    for c in cast("list[object]", raw.get("conflicts", [])):
        if not isinstance(c, dict):
            continue
        cd = cast("dict[str, object]", c)
        conflicts.append(Conflict(
            conflict_category=str(cd.get("conflict_category", "semantic_conflict_unknown")),
            node_a=str(cd.get("node_a", "")),
            node_b=str(cd.get("node_b", "")),
            severity=str(cd.get("severity", "medium")),
        ))
    return ConflictReport(
        conflicts_id=str(raw.get("conflicts_id", "")),
        workgraph_id=str(raw.get("workgraph_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        conflicts=tuple(conflicts),
        blocks_integration=bool(raw.get("blocks_integration", False)),
        reason_codes=tuple(str(x) for x in cast("list[object]", raw.get("reason_codes", []))),
    )
