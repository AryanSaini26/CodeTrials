"""Rollout policy update planner.

Generates concrete, confirm-gated policy updates from rollout intelligence, targeting the AgentOps
routing/guardrail policy, the Agent FinOps policy, Release Assurance policy, incident-sensitive
policy, Intelligence packs, and CODEOWNERS guidance. Produces a dry-run patch; ``apply`` requires
explicit confirmation. Invalid updates are rejected. Buckets and reason codes only.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.rollout.common import make_id
from codetrials.rollout.evidence import CollectedEvidence
from codetrials.rollout.governance import detect_governance_gaps
from codetrials.rollout.policy_compliance import analyze_policy_compliance
from codetrials.rollout.portfolio import recommend_portfolio

_VALID_TARGETS: frozenset[str] = frozenset({
    "agentops_routing_policy", "agentops_guardrail_policy", "agent_finops_policy",
    "release_assurance_policy", "incident_sensitive_policy", "intelligence_packs",
    "codeowners_guidance",
})


@dataclass(frozen=True, slots=True)
class PolicyUpdate:
    target: str
    change_kind: str
    scope_bucket: str
    detail: str
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "target": self.target,
            "change_kind": self.change_kind,
            "scope_bucket": self.scope_bucket,
            "detail": self.detail,
            "reason_codes": list(self.reason_codes),
        }


@dataclass(frozen=True, slots=True)
class PolicyUpdatePlan:
    plan_id: str
    schema_version: str
    updates: tuple[PolicyUpdate, ...]
    confidence: str
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "plan_id": self.plan_id,
            "schema_version": self.schema_version,
            "updates": [u.to_dict() for u in self.updates],
            "confidence": self.confidence,
            "limitations": list(self.limitations),
        }


def build_policy_update_plan(evidence: CollectedEvidence) -> PolicyUpdatePlan:
    portfolio = recommend_portfolio(evidence)
    compliance = analyze_policy_compliance(evidence)
    gaps = detect_governance_gaps(evidence)

    updates: list[PolicyUpdate] = []
    seen: set[tuple[str, str]] = set()

    def _add(target: str, kind: str, scope: str, detail: str,
             reason_codes: tuple[str, ...]) -> None:
        key = (target, detail)
        if key in seen:
            return
        seen.add(key)
        updates.append(PolicyUpdate(target=target, change_kind=kind, scope_bucket=scope,
                                    detail=detail, reason_codes=reason_codes))

    for rec in portfolio.recommendations:
        if rec.decision == "pause_agent_rollout":
            _add("agentops_routing_policy", "route_to_human", rec.task_category,
                 f"Route {rec.agent_category}/{rec.task_category} to human ownership.",
                 rec.reason_codes)
            _add("incident_sensitive_policy", "tighten", rec.task_category,
                 f"Apply incident-sensitive controls to {rec.task_category}.", rec.reason_codes)
        elif rec.decision == "restrict_agent":
            _add("agentops_routing_policy", "route_to_fallback", rec.task_category,
                 f"Prefer a fallback agent over {rec.agent_category} for {rec.task_category}.",
                 rec.reason_codes)
        elif rec.decision == "expand_agent":
            _add("agentops_routing_policy", "route_to_agent", rec.task_category,
                 f"Allow {rec.agent_category} for {rec.task_category} under standard guardrails.",
                 rec.reason_codes)

    for event in compliance.missing_guardrail_events:
        _add("agentops_guardrail_policy", "require_strict_guardrails",
             str(event.get("task_category", "sensitive")),
             "Require strict guardrails for sensitive tasks currently missing controls.",
             ("SENSITIVE_TASKS_WITHOUT_GUARDRAILS",))
    if compliance.bypass_events:
        _add("agentops_routing_policy", "enforce_gating", "org",
             "Enforce AgentOps policy gating; bypass events were detected.",
             ("POLICY_BYPASS_DETECTED",))

    for gap in gaps.gaps:
        if gap.category == "missing_budget_limit":
            _add("agent_finops_policy", "add_budget_limit", gap.affected_scope_bucket,
                 "Add a monthly budget limit and approval action.", ())
        elif gap.category == "missing_release_assurance":
            _add("release_assurance_policy", "require_release_assurance",
                 gap.affected_scope_bucket,
                 "Require Release Assurance for release-sensitive agent work.", ())
        elif gap.category == "missing_incident_feedback":
            _add("incident_sensitive_policy", "wire_incident_feedback", gap.affected_scope_bucket,
                 "Feed incident attribution back into rollout risk.", ())
        elif gap.category == "missing_policy_update_loop":
            _add("intelligence_packs", "enable_policy_loop", gap.affected_scope_bucket,
                 "Enable the rollout policy-update loop via Intelligence packs.", ())
        elif gap.category == "missing_human_review_policy":
            _add("codeowners_guidance", "require_human_review", gap.affected_scope_bucket,
                 "Add CODEOWNERS guidance requiring human review for sensitive domains.", ())

    return PolicyUpdatePlan(
        plan_id=make_id("ctpolupd", [u.to_dict() for u in updates]),
        schema_version="1.0",
        updates=tuple(updates),
        confidence=evidence.confidence,
        limitations=(
            "This plan proposes changes; applying them is confirm-gated and reversible.",
            "Updates are described as buckets/categories, never with raw identifiers.",
        ),
    )


def validate_policy_update_plan(plan: PolicyUpdatePlan) -> list[str]:
    errors: list[str] = []
    for update in plan.updates:
        if update.target not in _VALID_TARGETS:
            errors.append(f"invalid policy target: {update.target}")
        if not update.detail:
            errors.append("update detail required")
    return errors


def render_dry_run(plan: PolicyUpdatePlan) -> str:
    lines = [f"# Rollout policy update plan {plan.plan_id} (dry-run)", ""]
    if not plan.updates:
        lines.append("No policy updates recommended.")
    for update in plan.updates:
        lines.append(f"## {update.target} — {update.change_kind} ({update.scope_bucket})")
        lines.append(f"- {update.detail}")
        if update.reason_codes:
            lines.append(f"- Reason codes: {', '.join(update.reason_codes)}")
        lines.append("")
    lines.append("Re-run with --confirm to record this plan as applied.")
    return "\n".join(lines) + "\n"


def apply_policy_update_plan(
    repo_root: Path, plan: PolicyUpdatePlan, *, confirm: bool
) -> dict[str, object]:
    """Record the plan as applied (confirm-gated). Does not mutate external policies directly."""
    errors = validate_policy_update_plan(plan)
    if errors:
        return {"applied": False, "errors": errors}
    if not confirm:
        return {"applied": False, "dry_run": True, "updates": len(plan.updates)}
    from codetrials.rollout.store import save_record
    save_record(repo_root, "recommendations", f"policy-update-{plan.plan_id}", plan.to_dict())
    return {"applied": True, "updates": len(plan.updates), "plan_id": plan.plan_id}


def policy_update_from_dict(raw: dict[str, object]) -> PolicyUpdatePlan:
    updates: list[PolicyUpdate] = []
    for u in cast("list[object]", raw.get("updates", [])):
        if not isinstance(u, dict):
            continue
        ud = cast("dict[str, object]", u)
        updates.append(PolicyUpdate(
            target=str(ud.get("target", "")),
            change_kind=str(ud.get("change_kind", "")),
            scope_bucket=str(ud.get("scope_bucket", "org")),
            detail=str(ud.get("detail", "")),
            reason_codes=tuple(str(x) for x in cast("list[object]", ud.get("reason_codes", []))),
        ))
    return PolicyUpdatePlan(
        plan_id=str(raw.get("plan_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        updates=tuple(updates),
        confidence=str(raw.get("confidence", "low")),
        limitations=tuple(str(x) for x in cast("list[object]", raw.get("limitations", []))),
    )
