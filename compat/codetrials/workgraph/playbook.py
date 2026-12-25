"""Verified playbook model, library, matching, and improvement (Phases 26-28).

Compiles successful WorkGraphs into reusable verified playbooks (YAML), validates and verifies them
against source evidence, matches playbooks to new requirements, applies them to generate a graph,
and improves them from future outcomes. Failed source graphs are rejected; sensitive playbooks need
stricter reuse policies. Public-safe: categories, node types, guardrails, and hashes only.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import cast

import yaml

from codetrials.workgraph.common import hash_obj, make_id
from codetrials.workgraph.pipeline import WorkGraphArtifacts
from codetrials.workgraph.requirement import Requirement

_SENSITIVE_DOMAINS = frozenset({"payment", "auth", "security", "ci", "infra", "data"})
_SUCCESS_STATES = frozenset({"graph_complete", "graph_verified", "graph_partially_verified"})


@dataclass(frozen=True, slots=True)
class Playbook:
    playbook_id: str
    version: str
    name: str
    source_workgraph_hash: str
    applicable_requirement_categories: tuple[str, ...]
    applicable_risk_domains: tuple[str, ...]
    node_types: tuple[str, ...]
    required_guardrails: tuple[str, ...]
    verification_requirements: tuple[str, ...]
    confidence_required: str
    human_approval_required_for_sensitive_domains: bool
    status: str

    def to_dict(self) -> dict[str, object]:
        return {
            "version": self.version,
            "playbook_id": self.playbook_id,
            "name": self.name,
            "source_workgraph_hash": self.source_workgraph_hash,
            "applicable_requirement_categories": list(self.applicable_requirement_categories),
            "applicable_risk_domains": list(self.applicable_risk_domains),
            "nodes": [{"node_type": t} for t in self.node_types],
            "required_guardrails": list(self.required_guardrails),
            "verification_requirements": list(self.verification_requirements),
            "reuse_policy": {
                "confidence_required": self.confidence_required,
                "human_approval_required_for_sensitive_domains":
                    self.human_approval_required_for_sensitive_domains,
            },
            "status": self.status,
        }

    def to_yaml(self) -> str:
        return yaml.safe_dump(self.to_dict(), sort_keys=True, default_flow_style=False)


class PlaybookError(ValueError):
    pass


def compile_playbook(artifacts: WorkGraphArtifacts, *, name: str = "") -> Playbook:
    if artifacts.graph_status not in _SUCCESS_STATES:
        raise PlaybookError(
            f"cannot compile playbook from a {artifacts.graph_status} graph")
    req = artifacts.requirement
    objective = str(req.get("objective_category", "unknown"))
    risk = str(req.get("risk_domain", "standard"))
    node_types = tuple(dict.fromkeys(
        str(n.get("node_type")) for n in
        cast("list[dict[str, object]]", artifacts.workgraph.get("nodes", []))))
    guardrails = tuple(str(g) for g in
                       cast("list[object]", artifacts.workgraph.get("global_guardrails", [])))
    verifications: set[str] = set()
    for node in cast("list[dict[str, object]]",
                     artifacts.node_verification.get("node_verifications", [])):
        for contract in cast("list[object]", node.get("required_contracts", [])):
            verifications.add(str(contract))
    sensitive = risk in _SENSITIVE_DOMAINS
    default_name = name or f"safe-{objective}-{risk}"
    return Playbook(
        playbook_id=make_id("ctplay", [artifacts.workgraph.get("workgraph_id"), objective]),
        version="1.0",
        name=default_name,
        source_workgraph_hash=hash_obj(artifacts.workgraph),
        applicable_requirement_categories=(objective,),
        applicable_risk_domains=(risk,),
        node_types=node_types,
        required_guardrails=guardrails or ("pr_firewall",),
        verification_requirements=tuple(sorted(verifications)) or ("unit_tests",),
        confidence_required="high" if sensitive else "medium",
        human_approval_required_for_sensitive_domains=sensitive,
        status="playbook_verified",
    )


def playbook_from_dict(raw: dict[str, object]) -> Playbook:
    reuse = raw.get("reuse_policy", {})
    reuse_d = cast("dict[str, object]", reuse) if isinstance(reuse, dict) else {}
    nodes = raw.get("nodes", [])
    node_types = tuple(
        str(cast("dict[str, object]", n).get("node_type")) for n in cast("list[object]", nodes)
        if isinstance(n, dict))
    return Playbook(
        playbook_id=str(raw.get("playbook_id", "")),
        version=str(raw.get("version", "1.0")),
        name=str(raw.get("name", "")),
        source_workgraph_hash=str(raw.get("source_workgraph_hash", "")),
        applicable_requirement_categories=tuple(
            str(x) for x in cast("list[object]",
                                 raw.get("applicable_requirement_categories", []))),
        applicable_risk_domains=tuple(str(x) for x in cast("list[object]",
                                                           raw.get("applicable_risk_domains", []))),
        node_types=node_types,
        required_guardrails=tuple(str(x) for x in cast("list[object]",
                                                       raw.get("required_guardrails", []))),
        verification_requirements=tuple(
            str(x) for x in cast("list[object]", raw.get("verification_requirements", []))),
        confidence_required=str(reuse_d.get("confidence_required", "medium")),
        human_approval_required_for_sensitive_domains=bool(
            reuse_d.get("human_approval_required_for_sensitive_domains", True)),
        status=str(raw.get("status", "playbook_draft")),
    )


def load_playbook(text: str) -> Playbook:
    raw = yaml.safe_load(text)
    return playbook_from_dict(cast("dict[str, object]", raw) if isinstance(raw, dict) else {})


def validate_playbook(playbook: Playbook) -> list[str]:
    errors: list[str] = []
    if not playbook.playbook_id.startswith("ctplay_"):
        errors.append("playbook_id must start with ctplay_")
    if not playbook.node_types:
        errors.append("playbook has no nodes")
    if not playbook.applicable_requirement_categories:
        errors.append("playbook has no applicable requirement categories")
    if playbook.confidence_required not in {"low", "medium", "high"}:
        errors.append("invalid confidence_required")
    return errors


def verify_playbook(playbook: Playbook, *, source_workgraph: dict[str, object] | None = None
                    ) -> dict[str, object]:
    errors = validate_playbook(playbook)
    if playbook.status == "playbook_rejected":
        return {"verified": False, "errors": ["playbook was rejected"],
                "reason_codes": ["PLAYBOOK_VERIFICATION_FAILED"]}
    if source_workgraph is not None and hash_obj(source_workgraph) != \
            playbook.source_workgraph_hash:
        errors.append("source workgraph hash mismatch")
    verified = not errors
    return {
        "verified": verified,
        "errors": errors,
        "reason_codes": [] if verified else ["PLAYBOOK_VERIFICATION_FAILED"],
    }


@dataclass(frozen=True, slots=True)
class PlaybookMatch:
    playbook_id: str
    requirement_id: str
    matched: bool
    confidence: str
    requires_approval: bool
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "playbook_id": self.playbook_id,
            "requirement_id": self.requirement_id,
            "matched": self.matched,
            "confidence": self.confidence,
            "requires_approval": self.requires_approval,
            "reason_codes": list(self.reason_codes),
        }


def match_playbook(playbook: Playbook, requirement: Requirement) -> PlaybookMatch:
    category_match = requirement.objective_category in playbook.applicable_requirement_categories
    risk_match = requirement.risk_domain in playbook.applicable_risk_domains
    matched = category_match and risk_match
    sensitive = requirement.risk_domain in _SENSITIVE_DOMAINS
    reason_codes: list[str] = []
    if sensitive and not risk_match:
        matched = False
        reason_codes.append("WORKGRAPH_HIGH_RISK_SCOPE")
    if matched and playbook.confidence_required == "high" and requirement.complexity_bucket in {
            "unknown"}:
        confidence = "low"
    elif matched:
        confidence = "high" if category_match and risk_match else "medium"
    else:
        confidence = "low"
    requires_approval = bool(matched and (sensitive or confidence == "low"))
    if confidence == "low" and matched:
        reason_codes.append("WORKGRAPH_REQUIREMENT_AMBIGUOUS")
    return PlaybookMatch(
        playbook_id=playbook.playbook_id,
        requirement_id=requirement.requirement_id,
        matched=matched,
        confidence=confidence,
        requires_approval=requires_approval,
        reason_codes=tuple(reason_codes),
    )


def explain_playbook(playbook: Playbook) -> str:
    return (
        f"Playbook {playbook.playbook_id} '{playbook.name}' ({playbook.status}): "
        f"{len(playbook.node_types)} node types; applies to "
        f"{', '.join(playbook.applicable_requirement_categories)}; confidence required "
        f"{playbook.confidence_required}."
    )


# --- Improvement loop (Phase 28) ----------------------------------------------

def build_feedback(artifacts: WorkGraphArtifacts) -> dict[str, object]:
    counts: dict[str, int] = {}
    for node in cast("list[dict[str, object]]",
                     artifacts.node_verification.get("node_verifications", [])):
        counts[str(node.get("status"))] = counts.get(str(node.get("status")), 0) + 1
    failed = counts.get("node_retry_required", 0) + counts.get("node_failed", 0)
    paused = len(cast("list[object]", artifacts.monitor_summary.get("paused_nodes", [])))
    release = str(artifacts.release_gate.get("decision"))
    return {
        "node_failure_bucket": "high" if failed >= 3 else "medium" if failed else "none",
        "monitor_pause_bucket": "high" if paused >= 2 else "low" if paused else "none",
        "release_hold": release in {"release_hold", "release_requires_approval",
                                    "release_blocked"},
        "retry_bucket": str(artifacts.cost.get("retry_cost_bucket", "none")),
        "review_burden_bucket": str(
            artifacts.simulation.get("estimated_review_burden_bucket", "low")),
        "positive": failed == 0 and release == "release_allowed",
    }


def update_playbook(playbook: Playbook, feedback: dict[str, object]) -> Playbook:
    """Adjust a playbook from feedback: negative → stricter; positive → confidence may rise."""
    confidence = playbook.confidence_required
    guardrails = list(playbook.required_guardrails)
    order = {"low": 0, "medium": 1, "high": 2}
    inverse = {0: "low", 1: "medium", 2: "high"}
    if feedback.get("node_failure_bucket") in {"high", "medium"} or feedback.get("release_hold"):
        confidence = inverse[min(2, order.get(confidence, 1) + 1)]
        if "human_required" not in guardrails:
            guardrails.append("human_required")
        status = "playbook_verified"
    elif feedback.get("positive"):
        confidence = inverse[max(0, order.get(confidence, 1) - 1)]
        status = "playbook_verified"
    else:
        status = playbook.status
    return Playbook(
        playbook_id=playbook.playbook_id, version=playbook.version, name=playbook.name,
        source_workgraph_hash=playbook.source_workgraph_hash,
        applicable_requirement_categories=playbook.applicable_requirement_categories,
        applicable_risk_domains=playbook.applicable_risk_domains,
        node_types=playbook.node_types, required_guardrails=tuple(dict.fromkeys(guardrails)),
        verification_requirements=playbook.verification_requirements,
        confidence_required=confidence,
        human_approval_required_for_sensitive_domains=(
            playbook.human_approval_required_for_sensitive_domains),
        status=status,
    )


def save_playbook(repo_root: Path, playbook: Playbook) -> Path:
    from codetrials.workgraph.store import save_record

    return save_record(repo_root, "playbooks", playbook.playbook_id, playbook.to_dict())


def list_playbooks(repo_root: Path) -> list[Playbook]:
    from codetrials.workgraph.store import list_records

    return [playbook_from_dict(cast("dict[str, object]", r))
            for r in list_records(repo_root, "playbooks") if isinstance(r, dict)]
