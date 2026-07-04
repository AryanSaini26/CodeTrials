"""GitHub artifacts for WorkGraph (Phase 25).

Renders public-safe PR body, PR comment, issue comment, and check payload from WorkGraph artifacts.
Buckets, categories, decisions, and reason codes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.workgraph.pipeline import WorkGraphArtifacts
from codetrials.workgraph.proof import WorkGraphProof, verify_workgraph_proof

COMMENT_MARKER = "<!-- codetrials-workgraph-comment:v1 -->"

_DECISION_LABEL: dict[str, str] = {
    "graph_complete": "GRAPH VERIFIED",
    "graph_verified": "GRAPH VERIFIED",
    "graph_partially_verified": "GRAPH PARTIALLY VERIFIED",
    "graph_approval_required": "APPROVAL REQUIRED",
    "graph_integration_failed": "INTEGRATION FAILED",
    "graph_release_blocked": "RELEASE BLOCKED",
    "graph_failed": "GRAPH FAILED",
}


def _node_counts(artifacts: WorkGraphArtifacts) -> tuple[int, int, int]:
    verified = human = total = 0
    for node in cast("list[dict[str, object]]",
                     artifacts.node_verification.get("node_verifications", [])):
        total += 1
        status = str(node.get("status"))
        if status == "node_verified":
            verified += 1
        elif status == "node_human_required":
            human += 1
    return verified, human, total


def _decision(artifacts: WorkGraphArtifacts, proof: WorkGraphProof | None) -> str:
    if proof is not None:
        return proof.decision
    return artifacts.graph_status


def render_pr_comment(
    artifacts: WorkGraphArtifacts, proof: WorkGraphProof | None = None
) -> str:
    decision = _decision(artifacts, proof)
    label = _DECISION_LABEL.get(decision, decision.upper())
    verified, human, total = _node_counts(artifacts)
    req = artifacts.requirement
    return (
        f"{COMMENT_MARKER}\n\n"
        "## CodeTrials WorkGraph\n\n"
        f"**Decision:** {label}\n\n"
        f"**Requirement category:** {req.get('objective_category')}  \n"
        f"**Risk bucket:** {artifacts.simulation.get('estimated_risk_bucket')}  \n"
        f"**Nodes verified:** {verified}/{total}  \n"
        f"**Nodes requiring human review:** {human}  \n"
        "**Integration status:** "
        f"{artifacts.integration_verification.get('integration_status')}  \n"
        f"**Release gate:** {artifacts.release_gate.get('decision')}\n\n"
        "**Why**\n"
        f"- {verified} of {total} nodes verified.\n"
        f"- {human} sensitive node(s) required human approval.\n"
        "- Integration and release gate results are shown above.\n"
        "- All values are buckets/categories; no source or diffs are included.\n\n"
        "**Verification**\nRun:\n\n"
        "```bash\ncodetrials workgraph proof verify workgraph-proof.json\n```\n"
    )


def render_issue_comment(
    artifacts: WorkGraphArtifacts, proof: WorkGraphProof | None = None
) -> str:
    return render_pr_comment(artifacts, proof)


def render_pr_body(artifacts: WorkGraphArtifacts, proof: WorkGraphProof | None = None) -> str:
    verified, human, total = _node_counts(artifacts)
    return (
        "## CodeTrials WorkGraph integration\n\n"
        f"Decision: **{_DECISION_LABEL.get(_decision(artifacts, proof), 'PENDING')}**\n\n"
        f"- Requirement category: {artifacts.requirement.get('objective_category')}\n"
        f"- Nodes verified: {verified}/{total}\n"
        f"- Human-required nodes: {human}\n"
        f"- Release gate: {artifacts.release_gate.get('decision')}\n\n"
        "Only verified node outputs are integrated. Verify with "
        "`codetrials workgraph proof verify`.\n"
    )


def render_check(
    artifacts: WorkGraphArtifacts, proof: WorkGraphProof | None = None
) -> dict[str, object]:
    decision = _decision(artifacts, proof)
    conclusion = {
        "graph_complete": "success",
        "graph_verified": "success",
        "graph_partially_verified": "neutral",
        "graph_approval_required": "action_required",
        "graph_integration_failed": "failure",
        "graph_release_blocked": "failure",
        "graph_failed": "failure",
    }.get(decision, "neutral")
    verified, human, total = _node_counts(artifacts)
    return {
        "name": "codetrials-workgraph",
        "conclusion": conclusion,
        "decision": decision,
        "summary": {
            "requirement_category": artifacts.requirement.get("objective_category"),
            "risk_bucket": artifacts.simulation.get("estimated_risk_bucket"),
            "nodes_verified": verified,
            "nodes_total": total,
            "nodes_human_required": human,
            "integration_status": artifacts.integration_verification.get("integration_status"),
            "release_gate": artifacts.release_gate.get("decision"),
            "proof": "n/a" if proof is None else (
                "valid" if verify_workgraph_proof(proof) else "invalid"),
        },
    }
