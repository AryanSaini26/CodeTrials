"""AgentOps fallback and agent-switching planner.

Recommends a safe fallback strategy from a routing decision and a monitor result. Actual switching
is confirm-gated — AgentOps never auto-switches a running agent. When no fallback exists, the plan
recommends a human handoff.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import cast

FALLBACK_STRATEGIES: tuple[str, ...] = (
    "continue",
    "switch_to_fallback",
    "human_handoff",
)


@dataclass(frozen=True, slots=True)
class FallbackPlan:
    fallback_plan_id: str
    session_id: str
    current_agent: str
    fallback_agent: str
    strategy: str
    fallback_available: bool
    requires_confirmation: bool
    reason_codes: tuple[str, ...]
    created_at: str

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["reason_codes"] = list(self.reason_codes)
        return data


_HUMAN_DECISIONS = frozenset({"monitor_require_human", "monitor_block", "monitor_rollback_attempt"})
_SWITCH_DECISIONS = frozenset({"monitor_switch_agent", "monitor_pause", "monitor_warn"})


def build_fallback_plan(
    routing: dict[str, object], monitor: dict[str, object]
) -> FallbackPlan:
    current = str(routing.get("preferred_agent", ""))
    fallback = str(routing.get("fallback_agent", ""))
    session_id = str(monitor.get("session_id", ""))
    decision = str(monitor.get("decision", "monitor_continue"))
    reason_codes = tuple(str(c) for c in cast("list[object]", monitor.get("reason_codes", [])))
    available = bool(fallback) and fallback != current

    if decision == "monitor_continue":
        strategy = "continue"
    elif decision in _HUMAN_DECISIONS or not available:
        strategy = "human_handoff"
    elif decision in _SWITCH_DECISIONS:
        strategy = "switch_to_fallback"
    else:
        strategy = "human_handoff"

    material = f"{session_id}:{strategy}:{current}:{fallback}"
    return FallbackPlan(
        fallback_plan_id=f"ctfb_{hashlib.sha256(material.encode()).hexdigest()[:12]}",
        session_id=session_id,
        current_agent=current,
        fallback_agent=fallback,
        strategy=strategy,
        fallback_available=available,
        requires_confirmation=strategy != "continue",
        reason_codes=reason_codes,
        created_at=datetime.now(UTC).isoformat(),
    )


def fallback_from_dict(raw: dict[str, object]) -> FallbackPlan:
    return FallbackPlan(
        fallback_plan_id=str(raw.get("fallback_plan_id", "")),
        session_id=str(raw.get("session_id", "")),
        current_agent=str(raw.get("current_agent", "")),
        fallback_agent=str(raw.get("fallback_agent", "")),
        strategy=str(raw.get("strategy", "continue")),
        fallback_available=bool(raw.get("fallback_available", False)),
        requires_confirmation=bool(raw.get("requires_confirmation", False)),
        reason_codes=tuple(str(c) for c in cast("list[object]", raw.get("reason_codes", []))),
        created_at=str(raw.get("created_at", "")),
    )


@dataclass(frozen=True, slots=True)
class SwitchResult:
    session_id: str
    from_agent: str
    to_agent: str
    executed: bool
    note: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def switch_agent(plan: FallbackPlan, *, confirm: bool) -> SwitchResult:
    if not plan.fallback_available:
        return SwitchResult(plan.session_id, plan.current_agent, "", False,
                            "no fallback available; recommend human handoff")
    if not confirm:
        return SwitchResult(
            plan.session_id, plan.current_agent, plan.fallback_agent, False,
            f"switch to {plan.fallback_agent} requires --confirm",
        )
    return SwitchResult(
        plan.session_id, plan.current_agent, plan.fallback_agent, True,
        f"switch to {plan.fallback_agent} recorded locally (AgentOps does not auto-run agents)",
    )


def explain_fallback(plan: FallbackPlan) -> str:
    return (
        f"Fallback for {plan.session_id}: strategy '{plan.strategy}' "
        f"(current {plan.current_agent or '(none)'}, fallback {plan.fallback_agent or '(none)'}, "
        f"available={plan.fallback_available}). "
        f"Reason codes: {', '.join(plan.reason_codes) or 'none'}."
    )
