"""Enterprise Trust Bundle v2 and key lifecycle (v4.3, Trial 010).

The Trust Bundle is the relying party's explicit statement of whom it trusts: accepted issuers,
algorithms, and verification keys (current *and* previous), passport-version constraints, evidence
freshness thresholds, required assurance profiles, revoked issuers and keys, grace periods, and
clock skew. It is **offline-first and fail-closed**: trust never expands automatically, a missing
discovery can never trigger a permissive fallback, and a compromised key is refused immediately. Key
rotation preserves verification of older artifacts (previous keys stay valid unless revoked).
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import cast

from codetrials.exchange.issuers import IssuerKey, issuer_keys
from codetrials.exchange.signing import (
    ALLOWED_ALGORITHMS,
    Ed25519Provider,
    verifier_from_public_hex,
)

TRUST_BUNDLE_VERSION = "2.0"


@dataclass(frozen=True, slots=True)
class TrustedIssuer:
    issuer_id: str
    keys: tuple[IssuerKey, ...]  # current + previous verification keys
    accepted_passport_versions: tuple[str, ...] = ("2.0",)

    def to_public_dict(self) -> dict[str, object]:
        return {
            "issuer_id": self.issuer_id,
            "keys": [k.to_public_dict() for k in self.keys],
            "accepted_passport_versions": list(self.accepted_passport_versions),
        }


@dataclass(frozen=True, slots=True)
class TrustBundle:
    bundle_id: str
    issuers: tuple[TrustedIssuer, ...] = ()
    accepted_algorithms: tuple[str, ...] = ("ed25519",)
    revoked_issuers: tuple[str, ...] = ()
    revoked_key_ids: tuple[str, ...] = ()
    evidence_max_age_seconds: int = 86_400
    required_assurance_profiles: tuple[str, ...] = ()
    grace_period_seconds: int = 300
    max_clock_skew_seconds: int = 120
    offline_only: bool = True
    fail_closed_discovery: bool = True
    limitations: tuple[str, ...] = field(default_factory=lambda: (
        "offline-first: remote discovery never triggers a permissive fallback",
        "trust never expands automatically; a revoked key is refused immediately",
    ))

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": TRUST_BUNDLE_VERSION,
            "bundle_id": self.bundle_id,
            "issuers": [i.to_public_dict() for i in self.issuers],
            "accepted_algorithms": list(self.accepted_algorithms),
            "revoked_issuers": list(self.revoked_issuers),
            "revoked_key_ids": list(self.revoked_key_ids),
            "evidence_max_age_seconds": self.evidence_max_age_seconds,
            "required_assurance_profiles": list(self.required_assurance_profiles),
            "grace_period_seconds": self.grace_period_seconds,
            "max_clock_skew_seconds": self.max_clock_skew_seconds,
            "offline_only": self.offline_only,
            "fail_closed_discovery": self.fail_closed_discovery,
            "limitations": list(self.limitations),
            "label": "local_demo",
        }


@dataclass(frozen=True, slots=True)
class KeyResolution:
    key: IssuerKey | None
    reason_code: str  # "" when a usable key was resolved

    @property
    def ok(self) -> bool:
        return self.key is not None and not self.reason_code


def import_issuer(
    bundle: TrustBundle, issuer_metadata: object, *,
    accepted_passport_versions: tuple[str, ...] = ("2.0",),
) -> TrustBundle:
    """Add or refresh a trusted issuer from validated issuer metadata (revocations unchanged)."""
    if not isinstance(issuer_metadata, dict):
        return bundle
    data = cast("dict[str, object]", issuer_metadata)
    issuer_id = str(data.get("issuer_id", ""))
    if not issuer_id:
        return bundle
    keys = tuple(issuer_keys(data))
    existing = {i.issuer_id: i for i in bundle.issuers}
    # Merge: keep previously trusted keys and add new ones (rotation preserves old verification).
    prior = existing.get(issuer_id)
    merged_keys = _merge_keys(prior.keys if prior else (), keys)
    existing[issuer_id] = TrustedIssuer(
        issuer_id=issuer_id, keys=merged_keys,
        accepted_passport_versions=accepted_passport_versions)
    return replace(bundle, issuers=tuple(existing[i] for i in sorted(existing)))


def _merge_keys(prior: tuple[IssuerKey, ...], incoming: tuple[IssuerKey, ...]) -> tuple[
        IssuerKey, ...]:
    by_id: dict[str, IssuerKey] = {k.key_id: k for k in prior}
    for key in incoming:
        by_id[key.key_id] = key
    return tuple(by_id[k] for k in sorted(by_id))


def rotate_key(bundle: TrustBundle, issuer_id: str, new_key: IssuerKey) -> TrustBundle:
    """Add a new active key for an issuer; previous keys stay valid unless revoked."""
    return import_issuer(bundle, {"issuer_id": issuer_id, "keys": [new_key.to_public_dict()]})


def revoke_key(bundle: TrustBundle, key_id: str) -> TrustBundle:
    """Revoke a signing key immediately (refused even if still present in issuer metadata)."""
    return replace(bundle, revoked_key_ids=tuple(sorted({*bundle.revoked_key_ids, key_id})))


def revoke_issuer(bundle: TrustBundle, issuer_id: str) -> TrustBundle:
    """Revoke an entire issuer immediately."""
    return replace(bundle, revoked_issuers=tuple(sorted({*bundle.revoked_issuers, issuer_id})))


def resolve_verification_key(
    bundle: TrustBundle, *, issuer_id: str, key_id: str, algorithm: str,
) -> KeyResolution:
    """Resolve a usable verification key, failing closed with a stable reason code."""
    if algorithm not in ALLOWED_ALGORITHMS or algorithm not in bundle.accepted_algorithms:
        return KeyResolution(None, "EXCHANGE_ALGORITHM_UNSUPPORTED")
    if issuer_id in bundle.revoked_issuers:
        return KeyResolution(None, "EXCHANGE_ISSUER_REVOKED")
    issuer = next((i for i in bundle.issuers if i.issuer_id == issuer_id), None)
    if issuer is None:
        return KeyResolution(None, "EXCHANGE_ISSUER_UNKNOWN")
    if key_id in bundle.revoked_key_ids:
        return KeyResolution(None, "EXCHANGE_KEY_REVOKED")
    key = next((k for k in issuer.keys if k.key_id == key_id), None)
    if key is None:
        return KeyResolution(None, "EXCHANGE_KEY_UNKNOWN")
    if key.status == "revoked":
        return KeyResolution(None, "EXCHANGE_KEY_REVOKED")
    if key.algorithm != algorithm:
        return KeyResolution(None, "EXCHANGE_ALGORITHM_UNSUPPORTED")
    return KeyResolution(key, "")


def verifier_for(
    bundle: TrustBundle, *, issuer_id: str, key_id: str, algorithm: str,
) -> tuple[Ed25519Provider | None, str]:
    """Return a verify-only Ed25519 provider for a trusted key, or ``(None, reason_code)``."""
    resolution = resolve_verification_key(
        bundle, issuer_id=issuer_id, key_id=key_id, algorithm=algorithm)
    if not resolution.ok or resolution.key is None:
        return (None, resolution.reason_code)
    try:
        return (verifier_from_public_hex(resolution.key.public_key_hex), "")
    except ValueError:
        return (None, "EXCHANGE_KEY_UNKNOWN")


def parse_trust_bundle(payload: object) -> TrustBundle:
    """Parse a source-free trust-bundle dict into a TrustBundle (unknown fields ignored)."""
    if not isinstance(payload, dict):
        return TrustBundle(bundle_id="invalid")
    data = cast("dict[str, object]", payload)
    issuers: list[TrustedIssuer] = []
    raw_issuers = data.get("issuers")
    if isinstance(raw_issuers, list):
        for entry in cast("list[object]", raw_issuers):
            if isinstance(entry, dict):
                issuer = cast("dict[str, object]", entry)
                issuers.append(TrustedIssuer(
                    issuer_id=str(issuer.get("issuer_id", "")),
                    keys=tuple(issuer_keys(issuer)),
                    accepted_passport_versions=_str_tuple(
                        issuer.get("accepted_passport_versions"), ("2.0",))))
    return TrustBundle(
        bundle_id=str(data.get("bundle_id", "unknown")),
        issuers=tuple(issuers),
        accepted_algorithms=_str_tuple(data.get("accepted_algorithms"), ("ed25519",)),
        revoked_issuers=_str_tuple(data.get("revoked_issuers"), ()),
        revoked_key_ids=_str_tuple(data.get("revoked_key_ids"), ()),
        evidence_max_age_seconds=_int(data.get("evidence_max_age_seconds"), 86_400),
        required_assurance_profiles=_str_tuple(data.get("required_assurance_profiles"), ()),
        grace_period_seconds=_int(data.get("grace_period_seconds"), 300),
        max_clock_skew_seconds=_int(data.get("max_clock_skew_seconds"), 120),
        offline_only=bool(data.get("offline_only", True)),
        fail_closed_discovery=bool(data.get("fail_closed_discovery", True)),
    )


def _str_tuple(value: object, default: tuple[str, ...]) -> tuple[str, ...]:
    if isinstance(value, list):
        return tuple(str(v) for v in cast("list[object]", value))
    return default


def _int(value: object, default: int) -> int:
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    return default
