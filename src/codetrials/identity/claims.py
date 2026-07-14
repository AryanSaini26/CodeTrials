"""Source-free identity claim model (Phase 5).

Models identity claims for agents as source-free evidence. Missing / stale / tampered claims become
risk signals. Never stores issuer names, emails, URLs, raw certificates, or secrets — only category
and status buckets and a signature-status flag.
"""

from __future__ import annotations

from typing import cast

from codetrials.identity.common import find_forbidden_keys, hash_obj, sha
from codetrials.identity.reasons import CLAIM_TYPE_CATEGORIES

SCHEMA_VERSION = "1.0"

_ISSUER = ("identity_provider", "platform_service", "attestation_service", "self", "unknown")
_FRESHNESS = ("fresh", "current", "stale", "expired", "unknown")
_CONFIDENCE = ("low", "medium", "high", "unknown")
_ATTESTATION = ("attested", "self_declared", "unattested", "unknown")
_SIGNATURE = ("verified", "invalid", "unsigned", "unknown")


def _enum(value: object, allowed: tuple[str, ...]) -> str:
    text = str(value)
    return text if text in allowed else "unknown"


def _claim_entry(raw: object) -> dict[str, object]:
    data = cast("dict[str, object]", raw) if isinstance(raw, dict) else {}
    agent_key = str(data.get("agent_id", data.get("agent", hash_obj(data))))
    claim_key = str(data.get("claim_id", hash_obj(data)))
    entry: dict[str, object] = {
        "identity_claim_hash": sha("claim:" + claim_key),
        "agent_identity_hash": sha("agent:" + agent_key),
        "issuer_category": _enum(data.get("issuer", "unknown"), _ISSUER),
        "claim_type_category": _enum(data.get("claim_type", "unknown"), CLAIM_TYPE_CATEGORIES),
        "claim_freshness_bucket": _enum(data.get("freshness", "unknown"), _FRESHNESS),
        "claim_confidence_bucket": _enum(data.get("confidence", "unknown"), _CONFIDENCE),
        "attestation_status_bucket": _enum(data.get("attestation", "unknown"), _ATTESTATION),
        "signature_status_bucket": _enum(data.get("signature", "unknown"), _SIGNATURE),
        "reason_codes": [_claim_reason(data)],
    }
    entry["artifact_hash"] = hash_obj(entry)
    return entry


def _claim_reason(data: dict[str, object]) -> str:
    freshness = str(data.get("freshness", "unknown"))
    signature = str(data.get("signature", "unknown"))
    if signature == "invalid" or freshness == "expired":
        return "IDENTITY_CLAIM_INVALID"
    return "IDENTITY_CLAIM_READY"


def ingest_fixture(raw: object) -> dict[str, object]:
    claims_raw: list[object]
    if isinstance(raw, dict) and "claims" in raw:
        value = cast("dict[str, object]", raw).get("claims")
        claims_raw = list(cast("list[object]", value)) if isinstance(value, list) else []
    elif isinstance(raw, list):
        claims_raw = list(cast("list[object]", raw))
    else:
        claims_raw = [raw] if raw else []

    entries = [_claim_entry(item) for item in claims_raw]
    risky = [e for e in entries if "IDENTITY_CLAIM_INVALID" in cast(
        "list[object]", e["reason_codes"])]
    return {
        "schema_version": SCHEMA_VERSION,
        "claim_count": len(entries),
        "risk_signal_count": len(risky),
        "claims": entries,
        "missing": not entries,
        "state": "identity_warn" if entries and not risky else (
            "identity_insufficient_evidence" if not entries else "identity_warn"),
        "reason_code": (
            "IDENTITY_CLAIM_READY" if entries else "IDENTITY_POLICY_INSUFFICIENT_EVIDENCE"),
    }


def validate_claims(claims: object) -> dict[str, object]:
    if not isinstance(claims, dict):
        return {"valid": False, "forbidden": [], "state": "identity_invalid",
                "reason_code": "IDENTITY_CLAIM_INVALID"}
    data = cast("dict[str, object]", claims)
    structural = isinstance(data.get("claims"), list)
    forbidden = find_forbidden_keys(data)
    ok = structural and not forbidden
    return {
        "valid": ok,
        "forbidden": forbidden,
        "state": "identity_warn" if ok else "identity_invalid",
        "reason_code": (
            "IDENTITY_CLAIM_READY" if ok else (
                "IDENTITY_PRIVACY_VIOLATION" if forbidden else "IDENTITY_CLAIM_INVALID")),
    }


def explain_claims(claims: object) -> str:
    if not isinstance(claims, dict):
        return "Identity claims: unknown."
    data = cast("dict[str, object]", claims)
    if data.get("missing"):
        return "Identity claims: none present — recorded honestly as a risk signal."
    return (
        f"Identity claims: {data.get('claim_count', 0)} claim(s), "
        f"{data.get('risk_signal_count', 0)} risk signal(s) (stale/invalid). "
        "Category and status buckets only — no issuer names, emails, URLs, or secrets."
    )
