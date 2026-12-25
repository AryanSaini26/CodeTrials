"""Release plan generator.

Turns a risk profile and policy into a concrete, public-safe release plan: a rollout strategy,
required approvals/monitors/checks, whether a rollback plan is mandatory, and success/failure
criteria. ``auto`` selects a strategy from risk and evidence completeness.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import cast

STRATEGIES: tuple[str, ...] = (
    "standard", "canary", "blue_green", "staged_rollout", "manual_approval", "hold", "block",
)


@dataclass(frozen=True, slots=True)
class ReleasePlan:
    plan_id: str
    release_candidate_id: str
    strategy: str
    required_approvals: tuple[str, ...]
    required_monitors: tuple[str, ...]
    required_checks: tuple[str, ...]
    rollback_required: bool
    success_criteria: tuple[str, ...]
    failure_criteria: tuple[str, ...]
    created_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "plan_id": self.plan_id,
            "release_candidate_id": self.release_candidate_id,
            "strategy": self.strategy,
            "required_approvals": list(self.required_approvals),
            "required_monitors": list(self.required_monitors),
            "required_checks": list(self.required_checks),
            "rollback_required": self.rollback_required,
            "success_criteria": list(self.success_criteria),
            "failure_criteria": list(self.failure_criteria),
            "created_at": self.created_at,
        }


def plan_from_dict(item: dict[str, object]) -> ReleasePlan:
    def _tuple(key: str) -> tuple[str, ...]:
        value = item.get(key, [])
        return tuple(str(v) for v in cast("list[object]", value)) if isinstance(value, list) \
            else ()

    return ReleasePlan(
        plan_id=str(item.get("plan_id", "")),
        release_candidate_id=str(item.get("release_candidate_id", "")),
        strategy=str(item.get("strategy", "standard")),
        required_approvals=_tuple("required_approvals"),
        required_monitors=_tuple("required_monitors"),
        required_checks=_tuple("required_checks"),
        rollback_required=bool(item.get("rollback_required", False)),
        success_criteria=_tuple("success_criteria"),
        failure_criteria=_tuple("failure_criteria"),
        created_at=str(item.get("created_at", "")),
    )


def _monitors_for(risk_factors: tuple[str, ...]) -> list[str]:
    monitors: list[str] = ["error_rate", "latency"]
    if "PAYMENT_ROUTE_CHANGED" in risk_factors:
        monitors.append("payment_failure_rate")
    if "AUTH_ROUTE_CHANGED" in risk_factors:
        monitors.append("auth_failure_rate")
    if "PUBLIC_API_CHANGED" in risk_factors:
        monitors.append("availability")
    if "DATABASE_MIGRATION_CHANGED" in risk_factors:
        monitors.append("database_error")
    return sorted(set(monitors))


def _select_strategy(risk: str, missing_required: bool) -> str:
    if missing_required:
        return "block"
    if risk == "critical":
        return "manual_approval"
    if risk == "high":
        return "canary"
    if risk == "medium":
        return "canary"
    return "standard"


def build_plan(
    risk_profile: dict[str, object],
    policy: dict[str, object],
    *,
    strategy: str = "auto",
    missing_required_evidence: bool = False,
) -> ReleasePlan:
    risk = str(risk_profile.get("overall_risk", "low"))
    factors = tuple(str(f) for f in cast("list[object]",
                                         risk_profile.get("risk_factors", [])))
    controls = tuple(str(c) for c in cast("list[object]",
                                          risk_profile.get("required_controls", [])))
    chosen = strategy if strategy != "auto" else _select_strategy(risk, missing_required_evidence)
    if chosen not in STRATEGIES:
        chosen = "standard"

    approvals: list[str] = []
    domains = policy.get("sensitive_domains")
    if isinstance(domains, dict):
        for name, rule in cast("dict[str, object]", domains).items():
            record = cast("dict[str, object]", rule) if isinstance(rule, dict) else {}
            if bool(record.get("approval_required")):
                if name == "payments" and "PAYMENT_ROUTE_CHANGED" in factors:
                    approvals.append("payments_owner")
                if name == "auth" and "AUTH_ROUTE_CHANGED" in factors:
                    approvals.append("security_owner")
    if chosen in ("manual_approval",):
        approvals.append("release_manager")

    monitors = _monitors_for(factors)
    checks = ["acv_verified", "validation_proof_verified"]
    if "kernel_proof" not in controls:
        checks.append("kernel_proof_verified")

    rollback_required = risk in ("high", "critical") or "rollback_plan" in controls
    seed = f"{risk_profile.get('release_candidate_id', '')}:{chosen}:{risk}"
    return ReleasePlan(
        plan_id=f"ctplanrel_{hashlib.sha256(seed.encode()).hexdigest()[:12]}",
        release_candidate_id=str(risk_profile.get("release_candidate_id", "")),
        strategy=chosen,
        required_approvals=tuple(dict.fromkeys(approvals)),
        required_monitors=tuple(monitors),
        required_checks=tuple(dict.fromkeys(checks)),
        rollback_required=rollback_required,
        success_criteria=(
            "no monitor breaches during canary window",
            "error and latency within baseline buckets",
        ),
        failure_criteria=(
            "any rollback trigger fires",
            "security validation regression observed",
        ),
        created_at=datetime.now(UTC).isoformat(),
    )


def validate_plan(plan: ReleasePlan) -> list[str]:
    problems: list[str] = []
    if plan.strategy not in STRATEGIES:
        problems.append(f"invalid strategy: {plan.strategy}")
    if not plan.plan_id.startswith("ctplanrel_"):
        problems.append("invalid plan_id")
    return problems


def explain_plan(plan: ReleasePlan) -> str:
    lines = [
        "# Release plan",
        "",
        f"Strategy: **{plan.strategy}**",
        f"Rollback required: {plan.rollback_required}",
        "",
        f"Required approvals: {', '.join(plan.required_approvals) or 'none'}",
        f"Required monitors: {', '.join(plan.required_monitors) or 'none'}",
        f"Required checks: {', '.join(plan.required_checks) or 'none'}",
        "",
        "## Success criteria",
    ]
    lines += [f"- {c}" for c in plan.success_criteria]
    lines.append("")
    lines.append("## Failure criteria")
    lines += [f"- {c}" for c in plan.failure_criteria]
    lines.append("")
    return "\n".join(lines)
