"""AgentOps task router.

Routes a classified task to an agent, a fallback agent, human review, shadow mode, or a block,
using the compiled routing policy and (optionally) the trust model for confidence. Emits a
public-safe routing decision with reason codes and evidence hashes.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import cast

from codetrials.agentops.task import Task
from codetrials.agentops.trust import TrustModel


@dataclass(frozen=True, slots=True)
class RoutingDecision:
    routing_decision_id: str
    task_id: str
    task_category: str
    decision: str
    preferred_agent: str
    fallback_agent: str
    max_attempts: int
    required_guardrails: tuple[str, ...]
    confidence: str
    reason_codes: tuple[str, ...]
    evidence_hashes: dict[str, str]
    created_at: str

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["required_guardrails"] = list(self.required_guardrails)
        data["reason_codes"] = list(self.reason_codes)
        return data


def _hash_obj(obj: object) -> str:
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _decision_for_entry(entry: dict[str, object]) -> str:
    raw_decision = str(entry.get("decision", "")) if "decision" in entry else ""
    if raw_decision == "human_required":
        return "route_to_human"
    if raw_decision == "shadow_only":
        return "route_shadow_only"
    if raw_decision == "blocked":
        return "route_blocked"
    if "preferred_agent" in entry:
        return "route_to_agent"
    return "route_shadow_only"


def route_task(
    task: Task,
    policy: dict[str, object],
    *,
    trust_model: TrustModel | None = None,
) -> RoutingDecision:
    routing = cast("dict[str, object]", policy.get("task_routing", {}))
    entry = cast("dict[str, object]", routing.get(task.task_category, routing.get("unknown", {})))
    decision = _decision_for_entry(entry)
    preferred = str(entry.get("preferred_agent", ""))
    fallback = str(entry.get("fallback_agent", ""))
    max_attempts = int(cast("int", entry.get("max_attempts", 1)))
    guardrails = tuple(str(g) for g in cast("list[object]", entry.get("guardrails", [])))

    confidence = "low"
    reason_codes: list[str] = []
    profile = (
        trust_model.profile(preferred, task.task_category)
        if (trust_model is not None and preferred)
        else None
    )
    if decision == "route_to_human":
        reason_codes.append("HUMAN_REQUIRED_FOR_SENSITIVE_TASK")
        confidence = "high"
    elif decision == "route_shadow_only":
        reason_codes.append("INSUFFICIENT_ROUTING_EVIDENCE")
        confidence = "low"
    elif decision == "route_blocked":
        confidence = "high"
    elif decision == "route_to_agent":
        if profile is not None:
            confidence = profile.confidence
            if profile.trust_level == "trust_high":
                reason_codes.append("AGENT_HIGH_TRUST_FOR_TASK")
            elif profile.trust_level in {"trust_low", "trust_insufficient_evidence"}:
                reason_codes.append("AGENT_LOW_TRUST_FOR_TASK")
                decision = "route_to_fallback"
        else:
            reason_codes.append("AGENT_HIGH_TRUST_FOR_TASK")

    evidence_hashes = {
        "task": _hash_obj(task.to_dict()),
        "policy": _hash_obj(policy),
    }
    if trust_model is not None:
        evidence_hashes["trust_model"] = _hash_obj(trust_model.to_dict())

    material = f"{task.task_id}:{decision}:{preferred}"
    return RoutingDecision(
        routing_decision_id=f"ctroute_{hashlib.sha256(material.encode()).hexdigest()[:12]}",
        task_id=task.task_id,
        task_category=task.task_category,
        decision=decision,
        preferred_agent=preferred,
        fallback_agent=fallback,
        max_attempts=max_attempts,
        required_guardrails=guardrails,
        confidence=confidence,
        reason_codes=tuple(reason_codes),
        evidence_hashes=evidence_hashes,
        created_at=datetime.now(UTC).isoformat(),
    )


def routing_decision_from_dict(raw: dict[str, object]) -> RoutingDecision:
    return RoutingDecision(
        routing_decision_id=str(raw.get("routing_decision_id", "")),
        task_id=str(raw.get("task_id", "")),
        task_category=str(raw.get("task_category", "unknown")),
        decision=str(raw.get("decision", "route_shadow_only")),
        preferred_agent=str(raw.get("preferred_agent", "")),
        fallback_agent=str(raw.get("fallback_agent", "")),
        max_attempts=int(cast("int", raw.get("max_attempts", 1))),
        required_guardrails=tuple(
            str(g) for g in cast("list[object]", raw.get("required_guardrails", []))
        ),
        confidence=str(raw.get("confidence", "low")),
        reason_codes=tuple(str(c) for c in cast("list[object]", raw.get("reason_codes", []))),
        evidence_hashes={
            str(k): str(v)
            for k, v in cast("dict[str, object]", raw.get("evidence_hashes", {})).items()
        },
        created_at=str(raw.get("created_at", "")),
    )


def explain_routing(decision: RoutingDecision) -> str:
    target = decision.preferred_agent or "(none)"
    return (
        f"Task {decision.task_id} ({decision.task_category}) -> {decision.decision}. "
        f"Preferred agent: {target}, fallback: {decision.fallback_agent or '(none)'}, "
        f"confidence {decision.confidence}. "
        f"Guardrails: {', '.join(decision.required_guardrails) or 'none'}. "
        f"Reason codes: {', '.join(decision.reason_codes) or 'none'}."
    )
