"""AgentOps intervention engine.

Converts a monitor result into a single safe action. Mutating actions (pause, switch_agent,
require_human, rollback_attempt, block) require explicit confirmation before they are applied —
AgentOps never auto-runs agents, auto-switches, or auto-rolls back without confirmation.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import cast

from codetrials.agentops.monitor import MonitorResult

INTERVENTION_ACTIONS: tuple[str, ...] = (
    "continue",
    "warn",
    "pause",
    "switch_agent",
    "require_human",
    "rollback_attempt",
    "block",
)

_DECISION_TO_ACTION: dict[str, str] = {
    "monitor_continue": "continue",
    "monitor_warn": "warn",
    "monitor_pause": "pause",
    "monitor_switch_agent": "switch_agent",
    "monitor_require_human": "require_human",
    "monitor_rollback_attempt": "rollback_attempt",
    "monitor_block": "block",
}

_MUTATING_ACTIONS: frozenset[str] = frozenset({
    "pause", "switch_agent", "require_human", "rollback_attempt", "block",
})


@dataclass(frozen=True, slots=True)
class Intervention:
    intervention_id: str
    session_id: str
    monitor_decision: str
    action: str
    confidence: str
    requires_confirmation: bool
    reason_codes: tuple[str, ...]
    evidence_hashes: dict[str, str]
    created_at: str

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["reason_codes"] = list(self.reason_codes)
        return data


def build_intervention(result: MonitorResult) -> Intervention:
    action = _DECISION_TO_ACTION.get(result.decision, "warn")
    # Low confidence on an ambiguous pause/switch escalates to human ownership.
    if result.confidence == "low" and action in {"pause", "switch_agent"}:
        action = "require_human"
    requires_confirmation = action in _MUTATING_ACTIONS
    material = f"{result.session_id}:{action}:{result.decision}"
    return Intervention(
        intervention_id=f"ctintv_{hashlib.sha256(material.encode()).hexdigest()[:12]}",
        session_id=result.session_id,
        monitor_decision=result.decision,
        action=action,
        confidence=result.confidence,
        requires_confirmation=requires_confirmation,
        reason_codes=result.reason_codes,
        evidence_hashes={"monitor_result": result.prefix_features_hash},
        created_at=datetime.now(UTC).isoformat(),
    )


def intervention_from_dict(raw: dict[str, object]) -> Intervention:
    return Intervention(
        intervention_id=str(raw.get("intervention_id", "")),
        session_id=str(raw.get("session_id", "")),
        monitor_decision=str(raw.get("monitor_decision", "monitor_continue")),
        action=str(raw.get("action", "continue")),
        confidence=str(raw.get("confidence", "low")),
        requires_confirmation=bool(raw.get("requires_confirmation", False)),
        reason_codes=tuple(str(c) for c in cast("list[object]", raw.get("reason_codes", []))),
        evidence_hashes={
            str(k): str(v)
            for k, v in cast("dict[str, object]", raw.get("evidence_hashes", {})).items()
        },
        created_at=str(raw.get("created_at", "")),
    )


@dataclass(frozen=True, slots=True)
class ApplyResult:
    intervention_id: str
    action: str
    applied: bool
    note: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def apply_intervention(intervention: Intervention, *, confirm: bool) -> ApplyResult:
    """Apply an intervention. Mutating actions require ``confirm=True``."""
    if not intervention.requires_confirmation:
        return ApplyResult(intervention.intervention_id, intervention.action, True,
                           "non-mutating action applied")
    if not confirm:
        return ApplyResult(
            intervention.intervention_id, intervention.action, False,
            f"'{intervention.action}' requires --confirm; re-run to apply",
        )
    return ApplyResult(
        intervention.intervention_id, intervention.action, True,
        f"'{intervention.action}' recorded locally (AgentOps does not auto-execute agents)",
    )


def explain_intervention(intervention: Intervention) -> str:
    gate = "requires confirmation" if intervention.requires_confirmation else "auto-applies"
    return (
        f"Intervention for {intervention.session_id}: action '{intervention.action}' "
        f"(from {intervention.monitor_decision}, confidence {intervention.confidence}, {gate}). "
        f"Reason codes: {', '.join(intervention.reason_codes) or 'none'}."
    )
