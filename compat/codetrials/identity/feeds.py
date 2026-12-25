"""Source-free identity feed adapters for existing CodeTrials systems (Phase 17).

Projects the identity authorization decision into compact, source-free feeds that existing systems
(Gateway, MCP Trust, Change Assurance, Live, Trust Center, ADR) can consume as additional evidence.
These are read-only projections — they never grant or revoke real access, and they never rebuild the
target systems. Hashes, buckets, and reason codes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.identity.common import find_forbidden_keys, hash_obj
from codetrials.identity.reasons import FEED_TARGETS

SCHEMA_VERSION = "1.0"

# feed target -> canonical store filename.
FEED_FILENAMES: dict[str, str] = {
    "gateway": "gateway-identity-feed.json",
    "mcp-trust": "mcp-trust-identity-feed.json",
    "change": "change-identity-feed.json",
    "live": "live-identity-feed.json",
    "trust": "trust-identity-feed.json",
    "adr": "adr-identity-feed.json",
    "agentops": "agentops-identity-feed.json",
    "workgraph": "workgraph-identity-feed.json",
}


def _get(artifact: object, key: str, default: str = "unknown") -> str:
    if isinstance(artifact, dict):
        value = cast("dict[str, object]", artifact).get(key)
        if value is not None:
            return str(value)
    return default


def build_feed(
    target: str,
    *,
    policy: dict[str, object] | None = None,
    scope: dict[str, object] | None = None,
    temporal: dict[str, object] | None = None,
    proof: dict[str, object] | None = None,
    envelope: dict[str, object] | None = None,
    label: str = "local_demo",
) -> dict[str, object]:
    """Build a source-free identity feed projection for a target system."""
    target = target if target in FEED_TARGETS else "gateway"
    missing = [
        name for name, value in
        (("policy", policy), ("envelope", envelope)) if not isinstance(value, dict)]
    recommendation = _get(policy, "recommendation", "insufficient_evidence")

    feed: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "feed_target": target,
        "label": label,
        "agent_identity_hash": _get(policy, "agent_identity_hash", _get(
            envelope, "agent_identity_hash")),
        "authorization_envelope_hash": _get(
            envelope, "authorization_envelope_hash",
            _get(policy, "authorization_envelope_hash")),
        "recommendation_bucket": recommendation,
        "decision_state": _get(policy, "decision_state"),
        "overall_risk_bucket": _get(policy, "overall_risk_bucket", "low"),
        "worst_scope_risk_bucket": _get(scope, "worst_risk_bucket", "low"),
        "validity_bucket": _get(temporal, "validity_bucket"),
        "proof_status_bucket": _get(proof, "proof_status", "identity_proof_invalid"),
        "evidence_freshness_bucket": "missing" if missing else "fresh",
        "artifact_hashes": {
            "policy_decision": _get(policy, "artifact_hash"),
            "authorization_proof": _get(proof, "artifact_hash"),
        },
        "limitations": [
            "identity_feed_is_source_free_evidence_only",
            "identity_feed_does_not_grant_or_revoke_real_access",
        ],
        "reason_codes": (
            ["IDENTITY_FEED_READY"] if not missing
            else ["IDENTITY_FEED_READY", "IDENTITY_POLICY_INSUFFICIENT_EVIDENCE"]),
        "reason_code": "IDENTITY_FEED_READY",
    }
    feed["artifact_hash"] = hash_obj(feed)
    if find_forbidden_keys(feed):
        feed["reason_code"] = "IDENTITY_PRIVACY_VIOLATION"
    return feed


def feed_filename(target: str) -> str:
    return FEED_FILENAMES.get(target, "gateway-identity-feed.json")


def validate_feed(feed: object) -> dict[str, object]:
    if not isinstance(feed, dict):
        return {"valid": False, "forbidden": [], "reason_code": "IDENTITY_FEED_READY"}
    data = cast("dict[str, object]", feed)
    forbidden = find_forbidden_keys(data)
    structural = str(data.get("feed_target", "")) in FEED_TARGETS
    ok = structural and not forbidden
    return {
        "valid": ok,
        "forbidden": forbidden,
        "reason_code": (
            "IDENTITY_PRIVACY_VIOLATION" if forbidden else "IDENTITY_FEED_READY"),
    }


def explain_feed(feed: object) -> str:
    if not isinstance(feed, dict):
        return "Identity feed: unknown."
    data = cast("dict[str, object]", feed)
    return (
        f"Identity feed -> {data.get('feed_target', 'unknown')}: "
        f"{data.get('recommendation_bucket', 'unknown')}, overall risk "
        f"{data.get('overall_risk_bucket', 'low')}. "
        "Source-free evidence only — never grants or revokes real access."
    )
