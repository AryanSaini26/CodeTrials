"""Data-flow control (Phase 13).

Tracks and enforces data-flow rules across tool calls from a fixture trace. Each step is a labeled
data source flowing to a destination tool category with a permission. Sensitive-to-network and
customer-to-public flows are blocked; source-to-external requires approval; unknown-sensitive is
treated conservatively. Public-safe: labels, destination categories, decisions, and reason codes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.gateway.common import make_id
from codetrials.gateway.reasons import (
    DATA_LABELS,
    NETWORK_TOOL_CATEGORIES,
    worst_decision,
)

_SECRETY = frozenset({"secret_like", "credential_like"})
_EXTERNAL_DESTINATIONS = frozenset({"network", "cloud", "unknown"})


@dataclass(frozen=True, slots=True)
class DataflowEdge:
    from_label: str
    to_tool_category: str
    permission_category: str
    decision: str
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "from_label": self.from_label,
            "to_tool_category": self.to_tool_category,
            "permission_category": self.permission_category,
            "decision": self.decision,
            "reason_codes": list(self.reason_codes),
        }


@dataclass(frozen=True, slots=True)
class DataflowAnalysis:
    dataflow_id: str
    session_hash: str
    edges: tuple[DataflowEdge, ...]
    decision: str
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "dataflow_id": self.dataflow_id,
            "session_hash": self.session_hash,
            "edges": [e.to_dict() for e in self.edges],
            "decision": self.decision,
            "reason_codes": list(self.reason_codes),
        }


def _edge_decision(from_label: str, to_category: str) -> tuple[str, tuple[str, ...]]:
    if from_label not in DATA_LABELS:
        from_label = "unknown_sensitive"
    network_dest = to_category in NETWORK_TOOL_CATEGORIES
    if from_label in _SECRETY and network_dest:
        return "gateway_dataflow_blocked", ("GATEWAY_SECRET_TO_NETWORK_BLOCKED",)
    if from_label == "customer_sensitive" and to_category in {"network", "unknown", "mcp"}:
        return "gateway_dataflow_blocked", ("GATEWAY_CUSTOMER_DATA_TO_PUBLIC_TOOL_BLOCKED",)
    if from_label == "source_sensitive" and to_category in _EXTERNAL_DESTINATIONS:
        return "gateway_require_approval", ("GATEWAY_UNSAFE_PERMISSION",)
    if from_label in {"production_sensitive", "payment_sensitive"} and network_dest:
        return "gateway_require_approval", ("GATEWAY_PRODUCTION_ACTION_REQUIRES_APPROVAL",)
    if from_label == "unknown_sensitive" and network_dest:
        return "gateway_require_approval", ("GATEWAY_UNSAFE_PERMISSION",)
    return "gateway_allow", ()


def analyze_dataflow(trace: dict[str, object]) -> DataflowAnalysis:
    from codetrials.gateway.common import hash_obj

    steps = cast("list[object]", trace.get("steps", []))
    edges: list[DataflowEdge] = []
    all_reasons: list[str] = []
    decisions: list[str] = ["gateway_allow"]
    for step in steps:
        if not isinstance(step, dict):
            continue
        entry = cast("dict[str, object]", step)
        from_label = str(entry.get("from_label", "unknown_sensitive"))
        to_category = str(entry.get("to_tool_category", "unknown"))
        permission = str(entry.get("permission_category", "unknown"))
        decision, reasons = _edge_decision(from_label, to_category)
        edges.append(DataflowEdge(
            from_label=from_label, to_tool_category=to_category,
            permission_category=permission, decision=decision, reason_codes=reasons))
        decisions.append(decision)
        all_reasons.extend(reasons)
    overall = worst_decision(tuple(decisions))
    return DataflowAnalysis(
        dataflow_id=make_id("ctdf", [trace.get("session"), len(edges)]),
        session_hash=hash_obj({"session": trace.get("session", "")}),
        edges=tuple(edges), decision=overall, reason_codes=tuple(dict.fromkeys(all_reasons)))


def evaluate_dataflow(analysis: DataflowAnalysis) -> dict[str, object]:
    return {
        "dataflow_id": analysis.dataflow_id,
        "decision": analysis.decision,
        "blocked_edges": [e.to_dict() for e in analysis.edges
                          if e.decision == "gateway_dataflow_blocked"],
        "reason_codes": list(analysis.reason_codes),
    }


def dataflow_from_dict(raw: dict[str, object]) -> DataflowAnalysis:
    edges_raw = cast("list[object]", raw.get("edges", []))
    edges = tuple(
        DataflowEdge(
            from_label=str(cast("dict[str, object]", e).get("from_label", "unknown_sensitive")),
            to_tool_category=str(cast("dict[str, object]", e).get("to_tool_category", "unknown")),
            permission_category=str(cast("dict[str, object]", e).get(
                "permission_category", "unknown")),
            decision=str(cast("dict[str, object]", e).get("decision", "gateway_allow")),
            reason_codes=tuple(str(x) for x in cast(
                "list[object]", cast("dict[str, object]", e).get("reason_codes", []))))
        for e in edges_raw if isinstance(e, dict))
    return DataflowAnalysis(
        dataflow_id=str(raw.get("dataflow_id", "")),
        session_hash=str(raw.get("session_hash", "")),
        edges=edges,
        decision=str(raw.get("decision", "gateway_allow")),
        reason_codes=tuple(str(x) for x in cast("list[object]", raw.get("reason_codes", []))))


def explain_dataflow(analysis: DataflowAnalysis) -> str:
    blocked = sum(1 for e in analysis.edges if e.decision == "gateway_dataflow_blocked")
    return (
        f"Dataflow {analysis.dataflow_id}: {len(analysis.edges)} edges, {blocked} blocked; "
        f"overall {analysis.decision}."
    )
