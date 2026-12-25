"""Release gate evaluator.

Decides whether a release is allowed, allowed with monitoring, requires approval, held, or
blocked. Combines collected evidence, the risk profile, the release plan, and the presence of a
monitor pack and rollback plan. Modes: observe (record only), warn, enforce. Public-safe: a
decision, reason codes, required actions, and evidence hashes only.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import cast

from codetrials.release_assurance.reasons import worst_decision

MODES: tuple[str, ...] = ("observe", "warn", "enforce")
GATE_DECISIONS: tuple[str, ...] = (
    "release_allowed",
    "release_allowed_with_monitoring",
    "release_requires_approval",
    "release_hold",
    "release_blocked",
)

_REQUIRED_ACTION: dict[str, str] = {
    "MISSING_ACV_EVIDENCE": "attach ACV package before release",
    "MISSING_VALIDATION_PROOF": "attach validation proof for the sensitive change",
    "MONITOR_PACK_MISSING": "generate a post-release monitor pack",
    "ROLLBACK_PLAN_MISSING": "attach a rollback plan",
    "PAYMENT_ROUTE_CHANGED": "obtain payments owner approval",
    "AUTH_ROUTE_CHANGED": "obtain security owner approval",
    "CANARY_REQUIRED": "roll out via canary with the required monitors",
    "HIGH_BLAST_RADIUS_AI_CHANGE": "review high-blast-radius AI change",
}


@dataclass(frozen=True, slots=True)
class GateResult:
    gate_result_id: str
    release_candidate_id: str
    decision: str
    mode: str
    enforced: bool
    reason_codes: tuple[str, ...]
    required_actions: tuple[str, ...]
    evidence_hashes: dict[str, str]
    created_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "gate_result_id": self.gate_result_id,
            "release_candidate_id": self.release_candidate_id,
            "decision": self.decision,
            "mode": self.mode,
            "enforced": self.enforced,
            "reason_codes": list(self.reason_codes),
            "required_actions": list(self.required_actions),
            "evidence_hashes": dict(self.evidence_hashes),
            "created_at": self.created_at,
        }


def _evidence_index(evidence: dict[str, object]) -> dict[str, dict[str, object]]:
    index: dict[str, dict[str, object]] = {}
    for item in cast("list[object]", evidence.get("items", [])):
        record = cast("dict[str, object]", item)
        index[str(record.get("kind"))] = record
    return index


def _clamp(decision: str) -> str:
    if decision in GATE_DECISIONS:
        return decision
    # Rollback/outcome states cannot be a pre-release gate decision; treat as blocked.
    return "release_blocked"


def evaluate_gate(
    candidate: dict[str, object],
    evidence: dict[str, object],
    risk_profile: dict[str, object],
    plan: dict[str, object],
    *,
    mode: str = "enforce",
    monitor_pack_present: bool = False,
    rollback_plan_present: bool = False,
    rollback_available: bool = False,
) -> GateResult:
    mode = mode if mode in MODES else "enforce"
    index = _evidence_index(evidence)
    missing = {str(m) for m in cast("list[object]", evidence.get("missing", []))}
    factors = {str(f) for f in cast("list[object]", risk_profile.get("risk_factors", []))}
    risk = str(risk_profile.get("overall_risk", "low"))
    strategy = str(plan.get("strategy", "standard"))
    rollback_required = bool(plan.get("rollback_required"))

    codes: list[str] = []
    if "acv_package" in missing:
        codes.append("MISSING_ACV_EVIDENCE")
    if "PAYMENT_ROUTE_CHANGED" in factors:
        codes.append("PAYMENT_ROUTE_CHANGED")
        if "validation_proof" in missing:
            codes.append("MISSING_VALIDATION_PROOF")
    if "AUTH_ROUTE_CHANGED" in factors:
        codes.append("AUTH_ROUTE_CHANGED")
        if "validation_proof" in missing:
            codes.append("MISSING_VALIDATION_PROOF")
    if risk in ("high", "critical") and str(candidate.get("change_type")) == "ai_generated":
        codes.append("HIGH_BLAST_RADIUS_AI_CHANGE")
    sensitive = bool(factors & {"PAYMENT_ROUTE_CHANGED", "AUTH_ROUTE_CHANGED",
                                "PUBLIC_API_CHANGED", "DATABASE_MIGRATION_CHANGED"})
    if sensitive and not monitor_pack_present:
        codes.append("MONITOR_PACK_MISSING")
    if rollback_required and not rollback_plan_present and not rollback_available:
        codes.append("ROLLBACK_PLAN_MISSING")
    if strategy in ("canary", "staged_rollout", "blue_green"):
        codes.append("CANARY_REQUIRED")

    codes = list(dict.fromkeys(codes))
    decision = _clamp(worst_decision(tuple(codes)))

    # If the only approval-gated reasons are already satisfied by an approval, soften to
    # allowed-with-monitoring (still requires the monitors to run).
    approval = index.get("codeowners_approvals", {})
    approved = str(approval.get("bucket")) == "approved"
    approval_only = codes and all(
        c in ("PAYMENT_ROUTE_CHANGED", "AUTH_ROUTE_CHANGED", "CANARY_REQUIRED",
              "HIGH_BLAST_RADIUS_AI_CHANGE")
        for c in codes)
    if decision == "release_requires_approval" and approved and approval_only:
        decision = "release_allowed_with_monitoring"

    if not codes:
        decision = "release_allowed"

    actions = tuple(_REQUIRED_ACTION[c] for c in codes if c in _REQUIRED_ACTION)
    evidence_hashes = {
        kind: str(record.get("hash", "")) for kind, record in index.items()
        if record.get("hash")
    }
    seed = f"{candidate.get('release_candidate_id', '')}:{decision}:{','.join(sorted(codes))}"
    return GateResult(
        gate_result_id=f"ctgate_{hashlib.sha256(seed.encode()).hexdigest()[:12]}",
        release_candidate_id=str(candidate.get("release_candidate_id", "")),
        decision=decision,
        mode=mode,
        enforced=(mode == "enforce"),
        reason_codes=tuple(codes),
        required_actions=actions,
        evidence_hashes=evidence_hashes,
        created_at=datetime.now(UTC).isoformat(),
    )


def explain_gate(result: GateResult) -> str:
    lines = [
        "# Release gate",
        "",
        f"Decision: **{result.decision}** (mode {result.mode}, enforced {result.enforced})",
        "",
        "## Reason codes",
    ]
    lines += [f"- {code}" for code in result.reason_codes] or ["- none"]
    lines.append("")
    lines.append("## Required actions")
    lines += [f"- {action}" for action in result.required_actions] or ["- none"]
    lines.append("")
    return "\n".join(lines)
