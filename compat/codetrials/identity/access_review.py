"""Source-free access review (Phase 10).

Generates a periodic access review across the agent registry, delegation chain, authorization
envelope, scope risk, and temporal validity. It is an evidence artifact only — it recommends, it
never grants or revokes real access. Output is source-free: recommendation states, risk buckets, and
hashes only. No real identifiers, tool names, or scopes text.
"""

from __future__ import annotations

from typing import cast

from codetrials.identity.common import find_forbidden_keys, hash_obj, make_id
from codetrials.identity.reasons import (
    RECOMMENDATION_TO_STATE,
    risk_rank,
    worst_risk_bucket,
)

SCHEMA_VERSION = "1.0"


def _recommendation(
    worst_scope: str, validity: dict[str, object], claims_missing: bool,
) -> tuple[str, list[str]]:
    reasons: list[str] = ["IDENTITY_ACCESS_REVIEW_READY"]
    expired = bool(validity.get("expired"))
    orphaned = bool(validity.get("orphaned"))
    stale = bool(validity.get("stale"))

    if orphaned or expired:
        reasons.append("IDENTITY_AGENT_ORPHANED" if orphaned else "IDENTITY_AUTH_EXPIRED")
        return "revoke_or_rotate", reasons
    if worst_scope in ("critical",):
        reasons.append("IDENTITY_CREDENTIAL_OVERBROAD")
        return "deny_until_fixed", reasons
    if worst_scope == "high" or stale:
        if stale:
            reasons.append("IDENTITY_AGENT_STALE")
        return "require_human_approval", reasons
    if claims_missing:
        reasons.append("IDENTITY_POLICY_INSUFFICIENT_EVIDENCE")
        return "insufficient_evidence", reasons
    return "allow_with_evidence", reasons


def generate_review(
    envelope: dict[str, object] | None,
    scope_analysis: dict[str, object] | None,
    validity: dict[str, object] | None,
    *,
    claims: dict[str, object] | None = None,
) -> dict[str, object]:
    """Generate a source-free access review from prior identity artifacts."""
    env = envelope or {}
    scope = scope_analysis or {}
    valid = validity or {}
    worst_scope = str(scope.get("worst_risk_bucket", "low"))
    claims_missing = bool(claims.get("missing")) if isinstance(claims, dict) else False

    recommendation, reasons = _recommendation(worst_scope, valid, claims_missing)
    overall_risk = worst_risk_bucket(
        (worst_scope, str(valid.get("validity_bucket", "unknown"))), default="low")
    review: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "agent_identity_hash": str(env.get("agent_identity_hash", "unknown")),
        "authorization_envelope_hash": str(env.get("authorization_envelope_hash", "unknown")),
        "recommendation": recommendation,
        "decision_state": RECOMMENDATION_TO_STATE.get(
            recommendation, "identity_insufficient_evidence"),
        "worst_scope_risk_bucket": worst_scope,
        "validity_bucket": str(valid.get("validity_bucket", "unknown")),
        "overall_risk_bucket": overall_risk,
        "reason_codes": sorted(set(reasons)),
        "dry_run": True,
        "state": RECOMMENDATION_TO_STATE.get(recommendation, "identity_insufficient_evidence"),
        "reason_code": "IDENTITY_ACCESS_REVIEW_READY",
    }
    review["review_id"] = make_id("ctidrev", hash_obj(review))
    review["artifact_hash"] = hash_obj(review)
    if find_forbidden_keys(review):
        review["reason_code"] = "IDENTITY_PRIVACY_VIOLATION"
    return review


def summarize_reviews(reviews: list[dict[str, object]]) -> dict[str, object]:
    """Aggregate a batch of access reviews by recommendation (source-free counts)."""
    by_recommendation: dict[str, int] = {}
    worst = "low"
    for review in reviews:
        rec = str(review.get("recommendation", "insufficient_evidence"))
        by_recommendation[rec] = by_recommendation.get(rec, 0) + 1
        candidate = str(review.get("overall_risk_bucket", "low"))
        if risk_rank(candidate) > risk_rank(worst):
            worst = candidate
    return {
        "schema_version": SCHEMA_VERSION,
        "review_count": len(reviews),
        "by_recommendation": dict(sorted(by_recommendation.items())),
        "worst_overall_risk_bucket": worst,
        "reason_code": "IDENTITY_ACCESS_REVIEW_READY",
    }


def explain_review(review: object) -> str:
    if not isinstance(review, dict):
        return "Access review: unknown."
    data = cast("dict[str, object]", review)
    return (
        f"Access review (dry-run): recommendation {data.get('recommendation', 'unknown')}, "
        f"overall risk {data.get('overall_risk_bucket', 'low')}. "
        "Recommends only — never grants or revokes real access. Buckets and hashes only."
    )
