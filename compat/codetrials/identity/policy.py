"""Identity policy engine (Phase 12).

The decision core. Consumes the authorization envelope, scope-risk analysis, temporal-validity
report, identity claims, and delegation chain, and produces a single authorization recommendation
with a decision state and reason codes. Policy profiles tune strictness. Output is source-free:
recommendation state, decision state, risk buckets, reason codes, and hashes only.

The core question this answers: "Was this AI coding agent authorized to perform this task with these
tools and permissions at this time, and can we prove why?"
"""

from __future__ import annotations

from typing import cast

from codetrials.identity.common import find_forbidden_keys, hash_obj, make_id
from codetrials.identity.reasons import (
    RECOMMENDATION_STATES,
    RECOMMENDATION_TO_STATE,
    worst_risk_bucket,
)

SCHEMA_VERSION = "1.0"

POLICY_PROFILES: tuple[str, ...] = ("default", "strict", "lenient")

# Ordering of recommendation severity (higher index = more restrictive).
_SEVERITY: dict[str, int] = {
    "allow_with_evidence": 0,
    "insufficient_evidence": 1,
    "require_human_approval": 2,
    "deny_until_fixed": 3,
    "revoke_or_rotate": 4,
}


def _escalate(current: str, candidate: str) -> str:
    return candidate if _SEVERITY.get(candidate, 0) > _SEVERITY.get(current, 0) else current


def evaluate(
    envelope: dict[str, object] | None,
    scope_analysis: dict[str, object] | None = None,
    validity: dict[str, object] | None = None,
    *,
    claims: dict[str, object] | None = None,
    chain: dict[str, object] | None = None,
    profile: str = "default",
) -> dict[str, object]:
    """Evaluate the full identity authorization decision. Source-free output."""
    env = envelope or {}
    scope = scope_analysis or {}
    valid = validity or {}
    profile = profile if profile in POLICY_PROFILES else "default"

    reasons: list[str] = []
    recommendation = "allow_with_evidence"

    # Missing identity or delegation is disqualifying evidence.
    agent_hash = str(env.get("agent_identity_hash", "unknown"))
    delegation_hash = str(env.get("delegation_hash", "unknown"))
    if agent_hash == "unknown" or delegation_hash == "unknown":
        reasons.append("IDENTITY_POLICY_INSUFFICIENT_EVIDENCE")
        recommendation = _escalate(recommendation, "insufficient_evidence")

    # Temporal validity.
    if bool(valid.get("orphaned")):
        reasons.append("IDENTITY_AGENT_ORPHANED")
        recommendation = _escalate(recommendation, "revoke_or_rotate")
    if bool(valid.get("expired")):
        reasons.append("IDENTITY_AUTH_EXPIRED")
        recommendation = _escalate(recommendation, "revoke_or_rotate")
    if bool(valid.get("stale")):
        reasons.append("IDENTITY_AGENT_STALE")
        recommendation = _escalate(recommendation, "require_human_approval")

    # Scope risk.
    worst_scope = str(scope.get("worst_risk_bucket", "low"))
    if worst_scope == "critical":
        reasons.append("IDENTITY_CREDENTIAL_OVERBROAD")
        recommendation = _escalate(recommendation, "deny_until_fixed")
    elif worst_scope == "high":
        recommendation = _escalate(recommendation, "require_human_approval")

    # Delegation risks.
    for finding in cast("list[object]", (chain or {}).get("delegations", [])):
        if isinstance(finding, dict):
            codes = cast("list[object]", cast("dict[str, object]", finding).get("reason_codes", []))
            if "IDENTITY_RECURSIVE_DELEGATION_RISK" in codes:
                reasons.append("IDENTITY_RECURSIVE_DELEGATION_RISK")
                recommendation = _escalate(recommendation, "require_human_approval")
            if "IDENTITY_DELEGATION_OVERBROAD" in codes:
                reasons.append("IDENTITY_DELEGATION_OVERBROAD")
                recommendation = _escalate(recommendation, "require_human_approval")

    # Missing / invalid identity claims.
    if isinstance(claims, dict):
        if bool(claims.get("missing")):
            reasons.append("IDENTITY_POLICY_INSUFFICIENT_EVIDENCE")
            recommendation = _escalate(recommendation, "insufficient_evidence")
        elif int(cast("int", claims.get("risk_signal_count", 0) or 0)) > 0:
            reasons.append("IDENTITY_CLAIM_INVALID")
            recommendation = _escalate(recommendation, "require_human_approval")

    # Approval status of the envelope.
    if str(env.get("approval_status_bucket", "unknown")) in ("missing", "revoked"):
        recommendation = _escalate(recommendation, "require_human_approval")

    # Profile tuning.
    if profile == "strict":
        # Strict promotes any approval requirement toward denial, and warns on unknowns.
        if recommendation == "require_human_approval":
            recommendation = _escalate(recommendation, "deny_until_fixed")
        if worst_scope == "unknown":
            recommendation = _escalate(recommendation, "require_human_approval")
    elif profile == "lenient":
        # Lenient relaxes a lone approval requirement to allow-with-evidence when no hard risk.
        if recommendation == "require_human_approval" and worst_scope in ("low", "medium"):
            recommendation = "allow_with_evidence"

    if recommendation == "allow_with_evidence":
        reasons.append("IDENTITY_POLICY_TRUSTED")

    decision_state = RECOMMENDATION_TO_STATE.get(recommendation, "identity_insufficient_evidence")
    overall_risk = worst_risk_bucket(
        (worst_scope, str(valid.get("validity_bucket", "unknown"))), default="low")

    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "policy_profile": profile,
        "agent_identity_hash": agent_hash,
        "authorization_envelope_hash": str(env.get("authorization_envelope_hash", "unknown")),
        "recommendation": recommendation,
        "decision_state": decision_state,
        "worst_scope_risk_bucket": worst_scope,
        "validity_bucket": str(valid.get("validity_bucket", "unknown")),
        "overall_risk_bucket": overall_risk,
        "reason_codes": sorted(set(reasons)),
        "state": decision_state,
        "reason_code": _headline_reason(recommendation),
    }
    result["decision_id"] = make_id("ctidpolicy", hash_obj(result))
    result["artifact_hash"] = hash_obj(result)
    if find_forbidden_keys(result):
        result["reason_code"] = "IDENTITY_PRIVACY_VIOLATION"
    return result


def _headline_reason(recommendation: str) -> str:
    mapping = {
        "allow_with_evidence": "IDENTITY_POLICY_TRUSTED",
        "require_human_approval": "IDENTITY_POLICY_APPROVAL_REQUIRED",
        "deny_until_fixed": "IDENTITY_POLICY_BLOCKED",
        "revoke_or_rotate": "IDENTITY_POLICY_BLOCKED",
        "insufficient_evidence": "IDENTITY_POLICY_INSUFFICIENT_EVIDENCE",
    }
    return mapping.get(recommendation, "IDENTITY_POLICY_INSUFFICIENT_EVIDENCE")


def is_recommendation(value: str) -> bool:
    return value in RECOMMENDATION_STATES


def explain_decision(decision: object) -> str:
    if not isinstance(decision, dict):
        return "Identity policy decision: unknown."
    data = cast("dict[str, object]", decision)
    return (
        f"Identity policy [{data.get('policy_profile', 'default')}]: "
        f"{data.get('recommendation', 'unknown')} ({data.get('decision_state', 'unknown')}), "
        f"overall risk {data.get('overall_risk_bucket', 'low')}. "
        "Answers whether the agent was authorized, with evidence — buckets and hashes only."
    )
