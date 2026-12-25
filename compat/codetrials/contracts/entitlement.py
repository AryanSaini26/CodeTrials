"""Signed offline entitlement and package configuration (Trials 045-046).

Makes the product sellable without a billing platform: packages are represented as categories and
limits (never per-seat pricing), and a signed, offline-verifiable entitlement grants a package with
a grace period and clear expiration warnings. Entitlements embed no secret values and never cause a
destructive lockout.
"""

from __future__ import annotations

from typing import cast

from codetrials.contracts.common import (
    find_forbidden_keys,
    hash_obj,
    sign_canonical,
    verify_signature,
)

SCHEMA_VERSION = "1.0"

PACKAGES: tuple[str, ...] = ("assessment", "continuous-assurance", "enterprise-assurance")

_PACKAGE_LIMITS: dict[str, dict[str, str]] = {
    "assessment": {
        "contract_count": "0", "scope_bucket": "single_team", "run_frequency": "adhoc",
        "report_frequency": "none", "support_category": "email",
        "proof_retention_category": "pilot"},
    "continuous-assurance": {
        "contract_count": "1", "scope_bucket": "single_team", "run_frequency": "weekly",
        "report_frequency": "monthly", "support_category": "email",
        "proof_retention_category": "annual"},
    "enterprise-assurance": {
        "contract_count": "many", "scope_bucket": "multi_team", "run_frequency": "weekly",
        "report_frequency": "monthly", "support_category": "priority",
        "proof_retention_category": "multi_year"},
}


def package_config(package: str) -> dict[str, object]:
    package = package if package in PACKAGES else "continuous-assurance"
    return {
        "schema_version": SCHEMA_VERSION,
        "label": "local_demo",
        "package": package,
        "surface_categories": ["github", "mcp", "ci"],
        "limits": _PACKAGE_LIMITS[package],
        "reason_codes": ["CONTRACT_RUN_READY"],
        "limitations": ["package_uses_categories_and_limits_not_seat_based_pricing"],
    }


def _signed_payload(payload: dict[str, object]) -> dict[str, object]:
    data = dict(payload)
    data["signature"] = ""
    return data


def issue_entitlement(
    package: str, *, start: str = "2026-08-01", end: str = "2027-07-31",
    grace_days: int = 30, label: str = "local_demo",
) -> dict[str, object]:
    """Issue a signed, offline-verifiable entitlement (no secret values embedded)."""
    package = package if package in PACKAGES else "continuous-assurance"
    entitlement: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "artifact_type": "codetrials-entitlement",
        "label": label,
        "package": package,
        "limits": _PACKAGE_LIMITS[package],
        "term_start": start,
        "term_end": end,
        "grace_period_days": grace_days,
        "reason_codes": ["CONTRACT_RUN_READY"],
        "limitations": [
            "entitlement_is_signed_and_offline_verifiable",
            "no_secret_values_embedded_no_destructive_lockout",
        ],
        "signature": "",
    }
    entitlement["signature"] = sign_canonical(_signed_payload(entitlement))
    if find_forbidden_keys(entitlement):
        entitlement["reason_codes"] = ["CONTRACT_PRIVACY_VIOLATION"]
    return entitlement


def verify_entitlement(entitlement: object) -> bool:
    """Verify an entitlement signature offline."""
    if not isinstance(entitlement, dict):
        return False
    data = cast("dict[str, object]", entitlement)
    signature = str(data.get("signature", ""))
    if not signature:
        return False
    return verify_signature(_signed_payload(data), signature)


def entitlement_status(entitlement: object, *, as_of_date: str = "2026-08-01") -> dict[str, object]:
    """Report a source-free entitlement status with a clear expiration warning (no lockout)."""
    data: dict[str, object] = cast("dict[str, object]", entitlement) if isinstance(
        entitlement, dict) else {}
    verified = verify_entitlement(data)
    end = str(data.get("term_end", "9999-12-31"))
    expired = as_of_date > end
    status = "expired" if expired else ("active" if verified else "invalid")
    return {
        "schema_version": SCHEMA_VERSION,
        "label": "local_demo",
        "package": str(data.get("package", "unknown")),
        "status": status,
        "signature_verified": verified,
        "warning": (
            "entitlement expired; features continue with a warning (no destructive lockout)"
            if expired else "none"),
        "status_hash": hash_obj({"package": data.get("package"), "status": status}),
        "reason_codes": ["CONTRACT_RUN_READY"],
    }
