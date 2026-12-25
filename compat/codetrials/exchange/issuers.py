"""Issuer metadata and public-key discovery (v4.3, Trial 009).

An issuer is an agent vendor (or authorized assessment operator) that signs Assurance Passports.
This module lets a vendor publish versioned, source-free issuer metadata — a display *category* (not
customer PII), supported passport versions and algorithms, a static offline public-key set, and
optional (test-disabled) discovery/status/revocation endpoints — and lets a relying party validate
it. Metadata is public: it never contains private keys or secret values. HTTP discovery is optional
and disabled in tests; offline static metadata is the default and always works.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import cast

from codetrials.exchange.privacy import assert_exchange_public_artifact
from codetrials.exchange.signing import ALLOWED_ALGORITHMS, Ed25519Provider

ISSUER_METADATA_VERSION = "1.0"


@dataclass(frozen=True, slots=True)
class IssuerKey:
    key_id: str
    algorithm: str
    public_key_hex: str
    fingerprint: str
    status: str = "active"  # active | retired | revoked

    def to_public_dict(self) -> dict[str, object]:
        return {
            "key_id": self.key_id, "algorithm": self.algorithm,
            "public_key_hex": self.public_key_hex, "fingerprint": self.fingerprint,
            "status": self.status,
        }


def issuer_key_from_provider(provider: Ed25519Provider, *, status: str = "active") -> IssuerKey:
    material = provider.public_material()
    return IssuerKey(
        key_id=str(material["key_id"]), algorithm=str(material["algorithm"]),
        public_key_hex=str(material["public_key_hex"]),
        fingerprint=str(material["public_key_fingerprint"]), status=status)


@dataclass(frozen=True, slots=True)
class IssuerMetadata:
    issuer_id: str
    display_category: str  # e.g. "ai_code_review_vendor" — never a real company name
    supported_passport_versions: tuple[str, ...]
    supported_algorithms: tuple[str, ...]
    keys: tuple[IssuerKey, ...]
    privacy_profile: str = "source_free"
    metadata_expires_at: str = "2027-12-31T00:00:00Z"
    discovery_endpoint: str = ""  # optional; disabled in tests
    status_endpoint: str = ""
    revocation_endpoint: str = ""
    limitations: tuple[str, ...] = field(default_factory=lambda: (
        "issuer metadata is public verification material only; no private keys or secrets",
        "offline static keys are authoritative; HTTP discovery is optional and disabled in tests",
    ))

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": ISSUER_METADATA_VERSION,
            "issuer_id": self.issuer_id,
            "display_category": self.display_category,
            "supported_passport_versions": list(self.supported_passport_versions),
            "supported_algorithms": list(self.supported_algorithms),
            "keys": [k.to_public_dict() for k in self.keys],
            "privacy_profile": self.privacy_profile,
            "metadata_expires_at": self.metadata_expires_at,
            "endpoints": {
                "discovery": self.discovery_endpoint,
                "status": self.status_endpoint,
                "revocation": self.revocation_endpoint,
            },
            "limitations": list(self.limitations),
            "label": "local_demo",
        }

    def active_key(self, key_id: str) -> IssuerKey | None:
        for key in self.keys:
            if key.key_id == key_id and key.status == "active":
                return key
        return None


def build_issuer_metadata(
    *, issuer_id: str, display_category: str, provider: Ed25519Provider,
    supported_passport_versions: tuple[str, ...] = ("2.0",),
) -> dict[str, object]:
    """Build source-free issuer metadata from a vendor's public signing material."""
    key = issuer_key_from_provider(provider)
    metadata = IssuerMetadata(
        issuer_id=issuer_id, display_category=display_category,
        supported_passport_versions=supported_passport_versions,
        supported_algorithms=("ed25519",), keys=(key,))
    public = metadata.to_public_dict()
    assert_exchange_public_artifact(public, source="issuer-metadata.json")
    return public


def validate_issuer_metadata(payload: object) -> tuple[bool, list[str]]:
    """Structurally validate issuer metadata; reject insecure discovery and private material."""
    errors: list[str] = []
    if not isinstance(payload, dict):
        return (False, ["issuer metadata is not a mapping"])
    data = cast("dict[str, object]", payload)
    if str(data.get("schema_version")) != ISSUER_METADATA_VERSION:
        errors.append("unsupported issuer metadata version")
    for required in ("issuer_id", "display_category", "supported_algorithms", "keys"):
        if not data.get(required):
            errors.append(f"missing {required}")
    algorithms = data.get("supported_algorithms")
    if isinstance(algorithms, list):
        for algorithm in cast("list[object]", algorithms):
            if str(algorithm) not in ALLOWED_ALGORITHMS:
                errors.append(f"unsupported algorithm: {algorithm}")
    keys = data.get("keys")
    if isinstance(keys, list):
        for entry in cast("list[object]", keys):
            if isinstance(entry, dict):
                key = cast("dict[str, object]", entry)
                if any(secret in key for secret in ("seed", "private_key", "private_key_hex")):
                    errors.append("issuer key contains private material")
                if not key.get("public_key_hex"):
                    errors.append("issuer key missing public_key_hex")
    else:
        errors.append("keys must be a list")
    # Reject insecure (non-https) discovery schemes if a discovery endpoint is declared.
    endpoints = data.get("endpoints")
    if isinstance(endpoints, dict):
        discovery = str(cast("dict[str, object]", endpoints).get("discovery", ""))
        if discovery and not discovery.startswith("https://"):
            errors.append("discovery endpoint must use https")
    return (not errors, errors)


def issuer_keys(payload: object) -> list[IssuerKey]:
    """Extract the public verification keys from validated issuer metadata."""
    if not isinstance(payload, dict):
        return []
    raw = cast("dict[str, object]", payload).get("keys")
    keys: list[IssuerKey] = []
    if isinstance(raw, list):
        for entry in cast("list[object]", raw):
            if isinstance(entry, dict):
                key = cast("dict[str, object]", entry)
                keys.append(IssuerKey(
                    key_id=str(key.get("key_id", "")), algorithm=str(key.get("algorithm", "")),
                    public_key_hex=str(key.get("public_key_hex", "")),
                    fingerprint=str(key.get("fingerprint", "")),
                    status=str(key.get("status", "active"))))
    return keys
