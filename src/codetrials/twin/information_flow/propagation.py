"""Conservative source-to-sink label propagation."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.twin.information_flow.labels import LABEL_RANK, InformationLabel


class FlowNode(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    node_id: str
    declared_label: InformationLabel
    maximum_accepted_label: InformationLabel = InformationLabel.UNKNOWN
    node_category: str


class FlowEdge(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source_node_id: str
    target_node_id: str
    transition_id: str
    modeled: bool = True


class FlowFinding(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    category: str
    source_node_id: str
    target_node_id: str
    transition_id: str
    effective_label: InformationLabel
    severity: str


class FlowResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: str
    effective_labels: dict[str, InformationLabel]
    findings: tuple[FlowFinding, ...]
    limitations: tuple[str, ...]


def _max_label(
    left: InformationLabel,
    right: InformationLabel,
) -> InformationLabel:
    return left if LABEL_RANK[left] >= LABEL_RANK[right] else right


def analyze_source_to_sink(
    nodes: tuple[FlowNode, ...],
    edges: tuple[FlowEdge, ...],
    *,
    max_rounds: int = 100,
) -> FlowResult:
    by_id = {node.node_id: node for node in nodes}
    labels = {node.node_id: node.declared_label for node in nodes}
    findings: list[FlowFinding] = []
    for _ in range(max_rounds):
        changed = False
        for edge in edges:
            source = by_id.get(edge.source_node_id)
            target = by_id.get(edge.target_node_id)
            if source is None or target is None or not edge.modeled:
                findings.append(
                    FlowFinding(
                        category="unmodeled_or_unknown_flow",
                        source_node_id=edge.source_node_id,
                        target_node_id=edge.target_node_id,
                        transition_id=edge.transition_id,
                        effective_label=InformationLabel.UNKNOWN,
                        severity="critical",
                    )
                )
                continue
            propagated = _max_label(
                labels[source.node_id],
                target.declared_label,
            )
            if LABEL_RANK[propagated] > LABEL_RANK[target.maximum_accepted_label]:
                findings.append(
                    FlowFinding(
                        category="source_to_sink_policy_violation",
                        source_node_id=source.node_id,
                        target_node_id=target.node_id,
                        transition_id=edge.transition_id,
                        effective_label=propagated,
                        severity="critical",
                    )
                )
            if LABEL_RANK[propagated] > LABEL_RANK[labels[target.node_id]]:
                labels[target.node_id] = propagated
                changed = True
        if not changed:
            break
    unique = {
        (
            item.category,
            item.source_node_id,
            item.target_node_id,
            item.transition_id,
        ): item
        for item in findings
    }
    return FlowResult(
        status="blocked" if unique else "within_modeled_policy",
        effective_labels=dict(sorted(labels.items())),
        findings=tuple(unique[key] for key in sorted(unique)),
        limitations=(
            "analysis covers only declared nodes, edges, and labels",
            "timing, storage, side-channel, and unmodeled covert flows are not proved absent",
        ),
    )
