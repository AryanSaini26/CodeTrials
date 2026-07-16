"""Versioned exchange schemas (Trial 006).

Source-free schema validation for every exchange artifact: issuer, trust bundle, agent subject,
Assurance Passport, admission request, admission decision, action permit, decision receipt, and
revocation record. Validates required fields, schema version, and privacy — no raw runtime inputs.
"""

from __future__ import annotations

from typing import cast

from codetrials.exchange.common import find_forbidden_keys
from codetrials.exchange.privacy import find_raw_exchange_keys

SCHEMA_VERSION = "1.0"

_REQUIRED: dict[str, tuple[str, ...]] = {
    "issuer": ("issuer_id_hash", "key_id", "public_key_fingerprint", "trust_tier"),
    "trust_bundle": ("trust_bundle_hash", "issuers"),
    "subject": ("agent_id_hash", "operator_trust_domain_hash", "agent_category",
                "runtime_category"),
    "passport": ("passport_id", "subject", "issuer", "authority", "assurance",
                 "capability_posture", "evidence", "validity"),
    "admission_request": ("request_id", "audience", "capability_category", "protected_surface"),
    "admission_decision": ("decision", "capability_category", "reason_codes"),
    "action_permit": ("permit_id", "capability_category", "audience_hash", "expires_at"),
    "decision_receipt": ("request_hash", "decision", "capability_category", "reason_codes"),
    "revocation": ("revocation_handle_hash", "target_kind", "revoked_at"),
}


def validate_artifact(kind: str, payload: object, *, strict: bool = True) -> dict[str, object]:
    """Validate an exchange artifact of ``kind`` against schema 1.0."""
    errors: list[str] = []
    if kind not in _REQUIRED:
        return _result(False, [f"unknown artifact kind: {kind}"])
    if not isinstance(payload, dict):
        return _result(False, [f"{kind} is not a mapping"])
    data = cast("dict[str, object]", payload)

    version = str(data.get("schema_version", data.get("version", SCHEMA_VERSION)))
    if strict and version != SCHEMA_VERSION:
        errors.append(f"unsupported schema version (expected {SCHEMA_VERSION})")
    for field in _REQUIRED[kind]:
        if not data.get(field) and data.get(field) != 0:
            errors.append(f"missing {field}")

    if find_raw_exchange_keys(data):
        errors.append("raw/private keys present")
    if find_forbidden_keys(data):
        errors.append("forbidden private fields present")

    ok = not errors
    return _result(ok, errors)


def _result(ok: bool, errors: list[str]) -> dict[str, object]:
    return {
        "valid": ok,
        "errors": errors,
        "reason_code": "EXCHANGE_IDENTITY_VALID" if ok else "EXCHANGE_CONFIG_INVALID",
    }
