"""Source-free, non-executing remediation planner (Phase 11).

Generates a dry-run remediation plan from the choke points, scorecard, and blast-radius simulation.
The plan is always a dry-run: it is never executed live, and applying it is confirm-gated and
refused unless routed through existing confirm-gated systems (which this module never does). Output
is source-free: remediation categories, risk buckets, and hashes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.exposure.common import find_forbidden_keys, hash_obj, make_id
from codetrials.exposure.reasons import REMEDIATION_CATEGORIES, risk_rank

SCHEMA_VERSION = "1.0"

# Map a choke-point category to the remediation category it implies.
_CHOKEPOINT_TO_REMEDIATION: dict[str, str] = {
    "require_human_approval": "require_human_approval",
    "reduce_github_scope": "reduce_agent_scope",
    "reduce_ci_scope": "reduce_agent_scope",
    "block_mcp_tool": "remove_untrusted_tool",
    "require_mcp_auth": "require_mcp_auth",
    "expire_authorization": "expire_stale_authorization",
    "rotate_credential": "rotate_credential",
    "enforce_gateway_policy": "tighten_gateway_policy",
    "require_scanner_evidence": "require_scanner_evidence",
    "require_proof_before_merge": "require_proof_gate",
    "refresh_trust_evidence": "refresh_trust_evidence",
    "enable_adr_detection": "enable_adr_rule",
}

# Map a scorecard missing-evidence category to a remediation category.
_MISSING_EVIDENCE_TO_REMEDIATION: dict[str, str] = {
    "gateway_decision": "tighten_gateway_policy",
    "adr_incident": "enable_adr_rule",
    "trust_gap": "refresh_trust_evidence",
    "proof": "require_proof_gate",
    "policy": "add_live_pr_check",
}


def build_plan(
    chokepoints: object = None,
    scorecard: object = None,
    blast_radius: object = None,
    *,
    confirm_required: bool = True,
) -> dict[str, object]:
    """Build a dry-run, confirm-gated remediation plan. Never executes live."""
    actions: list[dict[str, object]] = []
    seen: set[str] = set()

    for choke in cast("list[object]", _dict(chokepoints).get("chokepoints", [])):
        if isinstance(choke, dict):
            c = cast("dict[str, object]", choke)
            category = _CHOKEPOINT_TO_REMEDIATION.get(str(c.get("choke_point_category")))
            if category and category not in seen:
                seen.add(category)
                actions.append({
                    "remediation_category": category,
                    "priority_bucket": _priority(str(c.get("impact_bucket", "low"))),
                    "reason_codes": ["EXPOSURE_REMEDIATION_PLAN_READY"],
                })

    for missing in cast("list[object]", _dict(scorecard).get("missing_evidence_categories", [])):
        category = _MISSING_EVIDENCE_TO_REMEDIATION.get(str(missing))
        if category and category not in seen:
            seen.add(category)
            actions.append({
                "remediation_category": category,
                "priority_bucket": "medium",
                "reason_codes": ["EXPOSURE_REMEDIATION_PLAN_READY"],
            })

    ordered = [
        a for c in REMEDIATION_CATEGORIES for a in actions
        if a["remediation_category"] == c]
    risk = str(_dict(blast_radius).get("blast_radius_bucket",
               _dict(scorecard).get("overall_exposure_bucket", "low")))

    plan: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "action_count": len(ordered),
        "actions": ordered,
        "risk_bucket": risk,
        "dry_run": True,
        "executed": False,
        "confirm_required": confirm_required,
        "allow_live_remediation": False,
        "reason_codes": ["EXPOSURE_REMEDIATION_PLAN_READY"],
        "state": "exposure_requires_remediation" if ordered else "exposure_low",
        "reason_code": "EXPOSURE_REMEDIATION_PLAN_READY",
    }
    plan["plan_id"] = make_id("ctexpremediation", hash_obj(plan))
    plan["artifact_hash"] = hash_obj(plan)
    if find_forbidden_keys(plan):
        plan["reason_code"] = "EXPOSURE_PRIVACY_VIOLATION"
    return plan


def _dict(value: object) -> dict[str, object]:
    return cast("dict[str, object]", value) if isinstance(value, dict) else {}


def _priority(impact_bucket: str) -> str:
    return {"high": "high", "medium": "medium", "low": "low", "none": "low"}.get(
        impact_bucket, "medium")


def apply_plan(
    plan: object, *, confirmed: bool = False, allow_live: bool = False,
) -> dict[str, object]:
    """Refuse to execute live: always a dry-run scaffold unless routed through confirm-gated tools.

    The safe default (``allow_live=False``) never touches real systems. Even with ``allow_live`` and
    ``confirmed``, this module performs no external calls or mutations — it only records intent so
    an out-of-band, confirm-gated operator tool can act.
    """
    data = _dict(plan)
    if not allow_live or not confirmed:
        return {
            "schema_version": SCHEMA_VERSION,
            "plan_id": str(data.get("plan_id", "unknown")),
            "executed": False,
            "dry_run": True,
            "reason": "remediation is dry-run and confirm-gated; live execution is disabled",
            "reason_code": "EXPOSURE_REMEDIATION_PLAN_READY",
        }
    return {
        "schema_version": SCHEMA_VERSION,
        "plan_id": str(data.get("plan_id", "unknown")),
        "executed": False,
        "dry_run": True,
        "recorded_intent": True,
        "reason": "intent recorded for an out-of-band confirm-gated operator; no live call made",
        "reason_code": "EXPOSURE_REMEDIATION_PLAN_READY",
    }


def validate_plan(plan: object) -> dict[str, object]:
    if not isinstance(plan, dict):
        return {"valid": False, "forbidden": [], "reason_code": "EXPOSURE_REMEDIATION_PLAN_READY"}
    data = cast("dict[str, object]", plan)
    forbidden = find_forbidden_keys(data)
    structural = isinstance(data.get("actions"), list)
    ok = structural and not forbidden
    return {
        "valid": ok,
        "forbidden": forbidden,
        "reason_code": (
            "EXPOSURE_PRIVACY_VIOLATION" if forbidden else "EXPOSURE_REMEDIATION_PLAN_READY"),
    }


def explain_plan(plan: object) -> str:
    if not isinstance(plan, dict):
        return "Remediation plan: unknown."
    data = cast("dict[str, object]", plan)
    cats = ", ".join(
        str(a.get("remediation_category"))
        for a in cast("list[dict[str, object]]", data.get("actions", []))) or "none"
    return (
        f"Remediation plan (dry-run, confirm-gated): {data.get('action_count', 0)} action(s) "
        f"[{cats}], risk {data.get('risk_bucket', 'low')}. "
        "Never executed live; recommends source-free control changes only."
    )


def sort_key(action: dict[str, object]) -> int:
    return risk_rank(str(action.get("priority_bucket", "low")))
