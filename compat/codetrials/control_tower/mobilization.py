"""Source-free remediation mobilization planner (Phase 11).

Maps triage items, failing controls, and breached SLOs to mobilization actions and owner categories.
The plan is always a dry-run: it is never executed live, and applying it is confirm-gated and
refused unless routed through existing confirm-gated systems (which this module never does). Output
is source-free: mobilization/owner categories, priority buckets, and hashes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.control_tower.common import find_forbidden_keys, hash_obj, make_id
from codetrials.control_tower.reasons import MOBILIZATION_ACTIONS, risk_rank

SCHEMA_VERSION = "1.0"

# signal category -> (mobilization action, owner category).
_SIGNAL_ACTION: dict[str, tuple[str, str]] = {
    "new_high_risk_agent": ("reduce_agent_scope", "security_team"),
    "new_stale_authorization": ("expire_authorization", "security_team"),
    "new_orphaned_agent": ("expire_authorization", "security_team"),
    "new_overbroad_credential": ("rotate_credential", "security_team"),
    "new_untrusted_mcp_tool": ("block_untrusted_tool", "appsec_team"),
    "new_mcp_auth_regression": ("require_mcp_auth", "appsec_team"),
    "new_permission_expansion": ("tighten_gateway_policy", "platform_team"),
    "new_unblocked_exposure_path": ("tighten_gateway_policy", "platform_team"),
    "new_blast_radius_increase": ("tighten_gateway_policy", "platform_team"),
    "new_agentic_change_without_proof": ("require_proof_before_merge", "appsec_team"),
    "new_github_ci_scope_expansion": ("require_github_check", "platform_team"),
    "new_scanner_evidence_missing": ("require_github_check", "appsec_team"),
    "new_trust_gap": ("refresh_trust_evidence", "security_team"),
    "new_adr_incident_category": ("enable_adr_rule", "security_team"),
    "new_proof_failure": ("require_proof_before_merge", "appsec_team"),
    "proof_before_merge": ("require_proof_before_merge", "appsec_team"),
    "mcp_auth_required": ("require_mcp_auth", "appsec_team"),
    "gateway_policy_enforced": ("tighten_gateway_policy", "platform_team"),
    "no_critical_unblocked_exposure_paths": ("tighten_gateway_policy", "platform_team"),
    "no_untrusted_mcp_network_tool": ("block_untrusted_tool", "appsec_team"),
    "no_agentic_pr_without_proof": ("require_proof_before_merge", "appsec_team"),
}


def build_plan(
    triage: object = None, *, confirm_required: bool = True,
) -> dict[str, object]:
    """Build a dry-run, confirm-gated mobilization plan. Never executes live."""
    triage_data = cast("dict[str, object]", triage) if isinstance(triage, dict) else {}
    seen: set[str] = set()
    actions: list[dict[str, object]] = []

    for item in cast("list[object]", triage_data.get("items", [])):
        if not isinstance(item, dict):
            continue
        i = cast("dict[str, object]", item)
        category = str(i.get("signal_category", ""))
        mapped = _SIGNAL_ACTION.get(category)
        if mapped is None:
            continue
        action, owner = mapped
        if action in seen:
            continue
        seen.add(action)
        actions.append({
            "mobilization_category": action,
            "owner_category": owner,
            "priority_bucket": str(i.get("priority_bucket", "medium")),
            "reason_codes": ["CONTROL_TOWER_MOBILIZATION_READY"],
        })

    # Always suggest scheduling a follow-up snapshot when there is work to do.
    if actions and "schedule_followup_snapshot" not in seen:
        actions.append({
            "mobilization_category": "schedule_followup_snapshot",
            "owner_category": "platform_team",
            "priority_bucket": "low",
            "reason_codes": ["CONTROL_TOWER_MOBILIZATION_READY"],
        })

    ordered = _order(actions)
    worst = _worst_priority(ordered)
    plan: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "snapshot_hash": str(triage_data.get("snapshot_hash", "unknown")),
        "action_count": len(ordered),
        "actions": ordered,
        "top_priority_bucket": worst,
        "dry_run": True,
        "executed": False,
        "confirm_required": confirm_required,
        "allow_live_remediation": False,
        "reason_codes": ["CONTROL_TOWER_MOBILIZATION_READY"],
        "state": "control_tower_action_required" if ordered else "control_tower_healthy",
        "reason_code": "CONTROL_TOWER_MOBILIZATION_READY",
    }
    plan["plan_id"] = make_id("ctmob", hash_obj(plan))
    plan["artifact_hash"] = hash_obj(plan)
    if find_forbidden_keys(plan):
        plan["reason_code"] = "CONTROL_TOWER_PRIVACY_VIOLATION"
    return plan


def _order(actions: list[dict[str, object]]) -> list[dict[str, object]]:
    by_category = {str(a["mobilization_category"]): a for a in actions}
    return [by_category[c] for c in MOBILIZATION_ACTIONS if c in by_category]


def _worst_priority(actions: list[dict[str, object]]) -> str:
    ranks = [risk_rank(str(a.get("priority_bucket", "low"))) for a in actions]
    if not ranks:
        return "low"
    top = max(ranks)
    return {4: "critical", 3: "high", 2: "medium", 1: "low"}.get(top, "low")


def apply_plan(
    plan: object, *, confirmed: bool = False, allow_live: bool = False,
) -> dict[str, object]:
    """Refuse to execute live: always a dry-run scaffold unless routed through confirm-gated tools.

    The safe default (``allow_live=False``) never touches real systems. Even with ``allow_live`` and
    ``confirmed``, this module performs no external call or mutation — it only records intent so an
    out-of-band, confirm-gated operator tool can act.
    """
    data = cast("dict[str, object]", plan) if isinstance(plan, dict) else {}
    if not allow_live or not confirmed:
        return {
            "schema_version": SCHEMA_VERSION,
            "plan_id": str(data.get("plan_id", "unknown")),
            "executed": False,
            "dry_run": True,
            "reason": "mobilization is dry-run and confirm-gated; live execution is disabled",
            "reason_code": "CONTROL_TOWER_MOBILIZATION_READY",
        }
    return {
        "schema_version": SCHEMA_VERSION,
        "plan_id": str(data.get("plan_id", "unknown")),
        "executed": False,
        "dry_run": True,
        "recorded_intent": True,
        "reason": "intent recorded for an out-of-band confirm-gated operator; no live call made",
        "reason_code": "CONTROL_TOWER_MOBILIZATION_READY",
    }


def validate_plan(plan: object) -> dict[str, object]:
    if not isinstance(plan, dict):
        return {"valid": False, "forbidden": [], "reason_code": "CONTROL_TOWER_MOBILIZATION_READY"}
    data = cast("dict[str, object]", plan)
    forbidden = find_forbidden_keys(data)
    structural = isinstance(data.get("actions"), list)
    ok = structural and not forbidden
    return {
        "valid": ok,
        "forbidden": forbidden,
        "reason_code": (
            "CONTROL_TOWER_PRIVACY_VIOLATION" if forbidden else "CONTROL_TOWER_MOBILIZATION_READY"),
    }


def explain_plan(plan: object) -> str:
    if not isinstance(plan, dict):
        return "Mobilization plan: unknown."
    data = cast("dict[str, object]", plan)
    cats = ", ".join(
        str(a.get("mobilization_category"))
        for a in cast("list[dict[str, object]]", data.get("actions", []))) or "none"
    return (
        f"Mobilization plan (dry-run, confirm-gated): {data.get('action_count', 0)} action(s) "
        f"[{cats}], top priority {data.get('top_priority_bucket', 'low')}. "
        "Never executed live; maps risk to owner categories and next actions only."
    )
