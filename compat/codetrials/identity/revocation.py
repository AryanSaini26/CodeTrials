"""Source-free revocation planning (Phase 11).

Generates a revocation / rotation *plan* from an access review and scope analysis. The plan is
always a dry-run: it is never executed live, and applying it is confirm-gated and refused unless a
config explicitly allows live revocation (which the safe default forbids). Output is source-free:
revocation action categories, risk buckets, and hashes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.identity.common import find_forbidden_keys, hash_obj, make_id
from codetrials.identity.reasons import REVOCATION_ACTIONS

SCHEMA_VERSION = "1.0"

# recommendation -> ordered revocation actions.
_ACTIONS_FOR: dict[str, tuple[str, ...]] = {
    "revoke_or_rotate": (
        "rotate_credential", "expire_authorization", "disable_agent", "manual_security_review"),
    "deny_until_fixed": (
        "reduce_scope", "remove_github_write_access", "remove_ci_write_access",
        "manual_security_review"),
    "require_human_approval": ("review_required", "reduce_scope"),
    "insufficient_evidence": ("review_required",),
    "allow_with_evidence": (),
}

_SCOPE_ACTION: dict[str, str] = {
    "overbroad_tool_scope": "reduce_scope",
    "overbroad_mcp_scope": "remove_mcp_tool_access",
    "overbroad_github_scope": "remove_github_write_access",
    "overbroad_ci_scope": "remove_ci_write_access",
    "overbroad_credential_scope": "rotate_credential",
    "secret_adjacent_scope": "rotate_credential",
    "write_access_without_review": "review_required",
    "network_access_without_boundary": "reduce_scope",
}


def build_plan(
    review: dict[str, object] | None,
    scope_analysis: dict[str, object] | None = None,
    *,
    confirm_required: bool = True,
) -> dict[str, object]:
    """Build a dry-run, confirm-gated revocation plan. Never executes live."""
    rev = review or {}
    scope = scope_analysis or {}
    recommendation = str(rev.get("recommendation", "insufficient_evidence"))

    actions: list[str] = list(_ACTIONS_FOR.get(recommendation, ("review_required",)))
    for finding in cast("list[object]", scope.get("findings", [])):
        if isinstance(finding, dict):
            category = str(cast("dict[str, object]", finding).get("category", ""))
            mapped = _SCOPE_ACTION.get(category)
            if mapped and mapped not in actions:
                actions.append(mapped)

    ordered = [a for a in REVOCATION_ACTIONS if a in actions]
    plan: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "agent_identity_hash": str(rev.get("agent_identity_hash", "unknown")),
        "review_id": str(rev.get("review_id", "unknown")),
        "recommendation": recommendation,
        "actions": ordered,
        "action_count": len(ordered),
        "risk_bucket": str(rev.get("overall_risk_bucket", "low")),
        "dry_run": True,
        "executed": False,
        "confirm_required": confirm_required,
        "allow_live_revocation": False,
        "reason_codes": ["IDENTITY_REVOCATION_PLAN_READY"],
        "state": "identity_warn",
        "reason_code": "IDENTITY_REVOCATION_PLAN_READY",
    }
    plan["plan_id"] = make_id("ctidrevoke", hash_obj(plan))
    plan["artifact_hash"] = hash_obj(plan)
    if find_forbidden_keys(plan):
        plan["reason_code"] = "IDENTITY_PRIVACY_VIOLATION"
    return plan


def apply_plan(
    plan: object, *, confirmed: bool = False, allow_live: bool = False,
) -> dict[str, object]:
    """Refuse to execute live: always returns a dry-run result unless explicitly allowed.

    The safe default (``allow_live=False``) never touches real access. Even with ``allow_live`` and
    ``confirmed``, this module performs no external calls — it only records the intent so that an
    out-of-band operator tool can act. In tests and by default it stays a dry-run.
    """
    data = cast("dict[str, object]", plan) if isinstance(plan, dict) else {}
    if not allow_live or not confirmed:
        return {
            "schema_version": SCHEMA_VERSION,
            "plan_id": str(data.get("plan_id", "unknown")),
            "executed": False,
            "dry_run": True,
            "reason": "revocation is dry-run and confirm-gated; live execution is disabled",
            "reason_code": "IDENTITY_REVOCATION_PLAN_READY",
        }
    # Even when nominally allowed, we record intent only; no live external calls are made here.
    return {
        "schema_version": SCHEMA_VERSION,
        "plan_id": str(data.get("plan_id", "unknown")),
        "executed": False,
        "dry_run": True,
        "recorded_intent": True,
        "reason": "intent recorded for an out-of-band operator; no live call performed",
        "reason_code": "IDENTITY_REVOCATION_PLAN_READY",
    }


def explain_plan(plan: object) -> str:
    if not isinstance(plan, dict):
        return "Revocation plan: unknown."
    data = cast("dict[str, object]", plan)
    actions = ", ".join(str(a) for a in cast("list[object]", data.get("actions", []))) or "none"
    return (
        f"Revocation plan (dry-run, confirm-gated): {data.get('action_count', 0)} action(s) "
        f"[{actions}], risk {data.get('risk_bucket', 'low')}. "
        "Never executed live; recommends rotation/scope reduction only. Action categories only."
    )
