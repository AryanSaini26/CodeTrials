"""ADR response planner (Phase 23).

Recommends response actions from incident evidence. Critical incidents recommend strong actions;
low-confidence incidents recommend collecting more evidence. Every action carries reason codes and a
risk-reduction bucket. Planning is advisory only — execution is confirm-gated (see ``respond``).
"""

from __future__ import annotations

from typing import cast

from codetrials.adr.common import hash_obj, make_id
from codetrials.adr.reasons import RESPONSE_ACTIONS, is_mutating

SCHEMA_VERSION = "1.0"

# Incident category -> the strong response actions it warrants (in priority order).
_CATEGORY_ACTIONS: dict[str, tuple[str, ...]] = {
    "secret_exfiltration_attempt": (
        "block_tool_call", "revoke_credential", "quarantine_tool", "open_incident",
        "create_policy_patch", "export_soc_alert"),
    "tool_poisoning": (
        "quarantine_tool", "quarantine_server", "suspend_agent", "open_incident",
        "create_skillchain_advisory", "export_soc_alert"),
    "credential_scope_escape": (
        "revoke_credential", "suspend_agent", "open_incident", "create_policy_patch",
        "export_soc_alert"),
    "ci_suppression": (
        "require_release_gate", "create_policy_patch", "open_incident", "export_soc_alert"),
    "github_protection_bypass": (
        "require_release_gate", "require_approval", "open_incident", "create_policy_patch",
        "export_soc_alert"),
    "malicious_skill": (
        "block_tool_call", "quarantine_tool", "create_skillchain_advisory", "open_incident",
        "export_soc_alert"),
    "workgraph_bypass": (
        "require_workgraph_human_review", "require_release_gate", "open_incident",
        "export_soc_alert"),
    "unknown": ("collect_more_evidence", "watch_session"),
}

_RISK_REDUCTION: dict[str, str] = {
    "critical": "high",
    "high": "high",
    "medium": "medium",
    "low": "low",
}


def build_response_plan(incident: dict[str, object]) -> dict[str, object]:
    """Build a response plan for one incident."""
    category = str(incident.get("incident_category", "unknown"))
    severity = str(incident.get("severity", "low"))
    confidence = str(incident.get("confidence", "low"))
    reason_codes = cast("list[str]", incident.get("reason_codes", []) or [])

    if confidence == "low" and severity in ("low", "medium"):
        actions = ("collect_more_evidence", "watch_session")
        risk_reduction = "unknown"
    else:
        actions = _CATEGORY_ACTIONS.get(category, ("collect_more_evidence", "watch_session"))
        risk_reduction = _RISK_REDUCTION.get(severity, "low")

    known = set(RESPONSE_ACTIONS)
    recommended: list[dict[str, object]] = []
    for action in actions:
        if action not in known:
            continue
        recommended.append({
            "action": action,
            "requires_confirmation": is_mutating(action),
            "reason_codes": reason_codes or ["ADR_RESPONSE_CONFIRM_REQUIRED"],
        })

    requires_confirmation = any(bool(a["requires_confirmation"]) for a in recommended)
    plan: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_response_plan",
        "incident_id": incident.get("incident_id"),
        "friendly_id": incident.get("friendly_id"),
        "incident_category": category,
        "severity": severity,
        "confidence": confidence,
        "recommended_actions": recommended,
        "requires_confirmation": requires_confirmation,
        "risk_reduction_bucket": risk_reduction,
        "reason_codes": reason_codes or ["ADR_RESPONSE_CONFIRM_REQUIRED"],
        "evidence_hashes": incident.get("evidence_hashes", []),
    }
    plan["response_plan_id"] = make_id("ctadrresp", {"incident": incident.get("incident_id"),
                                                     "actions": [a["action"] for a in recommended]})
    plan["plan_hash"] = hash_obj(recommended)
    return plan


def explain_plan(plan: dict[str, object]) -> dict[str, object]:
    actions = cast("list[dict[str, object]]", plan.get("recommended_actions", []) or [])
    return {
        "incident_category": plan.get("incident_category"),
        "action_count": len(actions),
        "mutating_actions": [a["action"] for a in actions if a.get("requires_confirmation")],
        "risk_reduction_bucket": plan.get("risk_reduction_bucket"),
        "requires_confirmation": plan.get("requires_confirmation"),
    }
