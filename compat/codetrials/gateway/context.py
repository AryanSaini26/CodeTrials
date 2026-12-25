"""Gateway context model (Phase 9).

Represents the task/runtime context that policy decisions depend on, built from a WorkGraph node, an
AgentOps routing decision, or manually. Sensitive contexts (auth/payment/ci/infra/security/incident)
tighten policy; missing context is handled conservatively. Public-safe: categories, buckets, and
hashes only.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.gateway.common import hash_obj, make_id

_RISK_DOMAINS = frozenset({
    "auth", "payment", "ci", "infra", "security", "data", "standard", "unknown",
})
_SENSITIVE_DOMAINS = frozenset({"auth", "payment", "ci", "infra", "security", "incident"})


@dataclass(frozen=True, slots=True)
class GatewayContext:
    context_id: str
    schema_version: str
    source: str
    task_category: str
    risk_domain: str
    agent_trust_level: str
    guardrail_profile: str
    approval_state: str
    repo_scope_hash: str
    evidence_hashes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "context_id": self.context_id,
            "schema_version": self.schema_version,
            "source": self.source,
            "task_category": self.task_category,
            "risk_domain": self.risk_domain,
            "agent_trust_level": self.agent_trust_level,
            "guardrail_profile": self.guardrail_profile,
            "approval_state": self.approval_state,
            "repo_scope_hash": self.repo_scope_hash,
            "evidence_hashes": list(self.evidence_hashes),
        }

    def is_sensitive(self) -> bool:
        return (self.risk_domain in _SENSITIVE_DOMAINS
                or self.guardrail_profile in {"strict", "human_required", "blocked"})


def _guardrail_for(risk_domain: str) -> str:
    if risk_domain in {"payment", "infra", "incident"}:
        return "human_required"
    if risk_domain in _SENSITIVE_DOMAINS:
        return "strict"
    return "standard"


def context_from_workgraph(
    workgraph: dict[str, object], node_id: str, *, agent_trust_level: str = "unknown",
) -> GatewayContext:
    nodes = cast("list[dict[str, object]]", workgraph.get("nodes", []))
    node = next((n for n in nodes if str(n.get("node_id")) == node_id),
                nodes[0] if nodes else {})
    task_category = str(node.get("task_category", "unknown"))
    risk_domain = str(node.get("risk_domain", "standard"))
    if risk_domain not in _RISK_DOMAINS:
        risk_domain = "unknown"
    return GatewayContext(
        context_id=make_id("ctgwctx", [workgraph.get("workgraph_id"), node_id]),
        schema_version="1.0",
        source="workgraph",
        task_category=task_category,
        risk_domain=risk_domain,
        agent_trust_level=agent_trust_level,
        guardrail_profile=str(node.get("guardrail_profile", _guardrail_for(risk_domain))),
        approval_state="required" if risk_domain in _SENSITIVE_DOMAINS else "unknown",
        repo_scope_hash=str(workgraph.get("repo_ref_hash", "")),
        evidence_hashes=(hash_obj(node),),
    )


def context_from_agentops(routing: dict[str, object]) -> GatewayContext:
    task_category = str(routing.get("task_category", "unknown"))
    risk_domain = str(routing.get("risk_domain", "standard"))
    if risk_domain not in _RISK_DOMAINS:
        risk_domain = "unknown"
    trust = str(routing.get("agent_trust_level", routing.get("trust_level", "unknown")))
    return GatewayContext(
        context_id=make_id("ctgwctx", [routing.get("routing_id", "agentops"), task_category]),
        schema_version="1.0",
        source="agentops",
        task_category=task_category,
        risk_domain=risk_domain,
        agent_trust_level=trust,
        guardrail_profile=_guardrail_for(risk_domain),
        approval_state="required" if risk_domain in _SENSITIVE_DOMAINS else "unknown",
        repo_scope_hash=str(routing.get("repo_ref_hash", "")),
        evidence_hashes=(hash_obj(routing),),
    )


def manual_context(
    *, task_category: str = "unknown", risk_domain: str = "unknown",
    agent_trust_level: str = "unknown",
) -> GatewayContext:
    if risk_domain not in _RISK_DOMAINS:
        risk_domain = "unknown"
    return GatewayContext(
        context_id=make_id("ctgwctx", [task_category, risk_domain, "manual"]),
        schema_version="1.0",
        source="manual",
        task_category=task_category,
        risk_domain=risk_domain,
        agent_trust_level=agent_trust_level,
        guardrail_profile=_guardrail_for(risk_domain),
        approval_state="unknown",
        repo_scope_hash="",
        evidence_hashes=(),
    )


def context_from_dict(raw: dict[str, object]) -> GatewayContext:
    return GatewayContext(
        context_id=str(raw.get("context_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        source=str(raw.get("source", "manual")),
        task_category=str(raw.get("task_category", "unknown")),
        risk_domain=str(raw.get("risk_domain", "unknown")),
        agent_trust_level=str(raw.get("agent_trust_level", "unknown")),
        guardrail_profile=str(raw.get("guardrail_profile", "standard")),
        approval_state=str(raw.get("approval_state", "unknown")),
        repo_scope_hash=str(raw.get("repo_scope_hash", "")),
        evidence_hashes=tuple(str(x) for x in cast("list[object]",
                                                   raw.get("evidence_hashes", []))),
    )


def validate_context(context: GatewayContext) -> list[str]:
    errors: list[str] = []
    if not context.context_id.startswith("ctgwctx_"):
        errors.append("context_id must start with ctgwctx_")
    if context.risk_domain not in _RISK_DOMAINS:
        errors.append(f"invalid risk_domain: {context.risk_domain}")
    return errors


def explain_context(context: GatewayContext) -> str:
    return (
        f"Context {context.context_id} ({context.source}): {context.task_category} in "
        f"{context.risk_domain}, guardrail {context.guardrail_profile}, sensitive "
        f"{context.is_sensitive()}."
    )
