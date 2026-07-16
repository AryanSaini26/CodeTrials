"""Federated trust bundles and cross-organization assurance proofs (Trials 040-047).

Federation lets a relying party in one organization admit an agent whose passport was issued in
another, without either side exposing private data or trusting a global registry. An organization
publishes a signed Federated Trust Bundle — a set of issuer fingerprints and trust tiers it accepts.
A Cross-Organization Assurance Proof is a portable, signed, source-free statement that a specific
admission decision was reached under a named issuer; any relying party can verify it offline against
its own trust bundle. CodeTrials is not a global public registry or certificate authority: bundles
are local, explicit, and revocable, and every check fails closed.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import cast

from codetrials.exchange.common import hash_obj, sign_canonical, verify_signature
from codetrials.exchange.reasons import TRUST_TIER_CATEGORIES


@dataclass(frozen=True, slots=True)
class Issuer:
    issuer_id_hash: str
    key_id: str
    public_key_fingerprint: str
    trust_tier: str = "external"

    def normalized_tier(self) -> str:
        return self.trust_tier if self.trust_tier in TRUST_TIER_CATEGORIES else "unknown"

    def to_public_dict(self) -> dict[str, object]:
        return {
            "issuer_id_hash": self.issuer_id_hash,
            "key_id": self.key_id,
            "public_key_fingerprint": self.public_key_fingerprint,
            "trust_tier": self.normalized_tier(),
        }


@dataclass(frozen=True, slots=True)
class ProofVerification:
    proof_status: str
    decision: str
    issuer_hash: str
    trust_tier: str
    reason_codes: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return self.proof_status == "valid"

    def to_public_dict(self) -> dict[str, object]:
        return {
            "proof_status": self.proof_status,
            "decision": self.decision,
            "issuer_hash": self.issuer_hash,
            "trust_tier": self.trust_tier,
            "reason_codes": list(self.reason_codes),
        }


def build_trust_bundle(
    issuers: Sequence[Issuer],
    *,
    bundle_id: str = "bundle-1",
    issued_at: str = "2026-08-01T12:00:00Z",
    revoked_issuers: Sequence[str] = (),
) -> dict[str, object]:
    """Build a signed, source-free federated trust bundle over a set of issuers."""
    issuer_dicts = [issuer.to_public_dict()
                    for issuer in sorted(issuers, key=lambda i: i.issuer_id_hash)]
    bundle: dict[str, object] = {
        "schema_version": "1.0",
        "bundle_id": bundle_id,
        "trust_bundle_hash": hash_obj(issuer_dicts),
        "issuers": issuer_dicts,
        "revoked_issuers": sorted(set(revoked_issuers)),
        "issued_at": issued_at,
        "label": "local_demo",
        "privacy": "source-free trust bundle; issuer hashes, fingerprints, and tiers only",
        "limitations": [
            "trust_bundle_is_local_and_explicit_not_a_global_registry",
            "no_security_guarantee_or_compliance_certification",
        ],
    }
    bundle["signature"] = sign_canonical(bundle)
    return bundle


def verify_trust_bundle(bundle: object) -> bool:
    """Verify a trust bundle's signature and that its issuer-set hash is intact. Fails closed."""
    if not isinstance(bundle, dict):
        return False
    data: dict[str, object] = cast("dict[str, object]", bundle)
    signature = data.get("signature")
    if not isinstance(signature, str):
        return False
    signed = {k: v for k, v in data.items() if k != "signature"}
    if not verify_signature(signed, signature):
        return False
    issuers = data.get("issuers")
    if not isinstance(issuers, list):
        return False
    issuer_list = cast("list[object]", issuers)
    return str(data.get("trust_bundle_hash", "")) == hash_obj(issuer_list)


def is_issuer_trusted(bundle: object, issuer_hash: str) -> bool:
    """Whether an issuer is present, unrevoked, and the bundle itself verifies. Fails closed."""
    if not verify_trust_bundle(bundle):
        return False
    data = cast("dict[str, object]", bundle)
    if issuer_hash in _str_list(data.get("revoked_issuers")):
        return False
    return any(_issuer_hash(entry) == issuer_hash for entry in _issuers(data))


def issuer_trust_tier(bundle: object, issuer_hash: str) -> str:
    """Return the trust tier for a trusted issuer, or ``unknown`` if it is not trusted."""
    if not is_issuer_trusted(bundle, issuer_hash):
        return "unknown"
    data = cast("dict[str, object]", bundle)
    for entry in _issuers(data):
        if _issuer_hash(entry) == issuer_hash:
            tier = str(entry.get("trust_tier", "unknown"))
            return tier if tier in TRUST_TIER_CATEGORIES else "unknown"
    return "unknown"


def build_assurance_proof(
    *,
    subject_hash: str,
    issuer_hash: str,
    home_trust_domain_hash: str,
    relying_audience: str,
    decision: str,
    capability_category: str,
    protected_surface: str,
    posture: str,
    request_hash: str,
    issued_at: str = "2026-08-01T12:05:00Z",
) -> dict[str, object]:
    """Build a portable, signed, source-free cross-organization assurance proof."""
    proof: dict[str, object] = {
        "schema_version": "1.0",
        "proof_kind": "cross_org_assurance",
        "subject_hash": subject_hash,
        "issuer_hash": issuer_hash,
        "home_trust_domain_hash": home_trust_domain_hash,
        "relying_audience": relying_audience,
        "decision": decision,
        "capability_category": capability_category,
        "protected_surface": protected_surface,
        "posture": posture,
        "request_hash": request_hash,
        "issued_at": issued_at,
        "label": "local_demo",
        "privacy": "source-free cross-org assurance proof; hashes, buckets, and decision only",
    }
    proof["signature"] = sign_canonical(proof)
    return proof


def verify_assurance_proof(
    proof: object, *, trust_bundle: object, relying_audience: str,
) -> ProofVerification:
    """Verify a cross-org proof: signature, issuer trust, audience. Fails closed."""
    if not isinstance(proof, dict):
        return ProofVerification("invalid", "deny", "unknown", "unknown",
                                 ("EXCHANGE_PRIVACY_VIOLATION",))
    data: dict[str, object] = cast("dict[str, object]", proof)
    decision = str(data.get("decision", "deny"))
    issuer_hash = str(data.get("issuer_hash", "unknown"))

    signature = data.get("signature")
    signed = {k: v for k, v in data.items() if k != "signature"}
    if not isinstance(signature, str) or not verify_signature(signed, signature):
        return ProofVerification("tampered", "deny", issuer_hash, "unknown",
                                 ("EXCHANGE_PASSPORT_TAMPERED",))
    if str(data.get("relying_audience", "")) != relying_audience:
        return ProofVerification("audience_mismatch", "deny", issuer_hash, "unknown",
                                 ("EXCHANGE_AUDIENCE_MISMATCH",))
    if not is_issuer_trusted(trust_bundle, issuer_hash):
        return ProofVerification("untrusted_issuer", "deny", issuer_hash, "unknown",
                                 ("EXCHANGE_ISSUER_UNTRUSTED",))
    tier = issuer_trust_tier(trust_bundle, issuer_hash)
    return ProofVerification("valid", decision, issuer_hash, tier, ("EXCHANGE_PASSPORT_VALID",))


def is_exchange_proof(payload: object) -> bool:
    """Whether a payload is a federated exchange artifact the external verifier recognizes."""
    if not isinstance(payload, dict):
        return False
    data = cast("dict[str, object]", payload)
    if "trust_bundle_hash" in data and "issuers" in data:
        return True
    return data.get("proof_kind") == "cross_org_assurance"


def _issuers(data: dict[str, object]) -> list[dict[str, object]]:
    raw = data.get("issuers")
    if isinstance(raw, list):
        return [cast("dict[str, object]", entry) for entry in cast("list[object]", raw)
                if isinstance(entry, dict)]
    return []


def _issuer_hash(entry: dict[str, object]) -> str:
    return str(entry.get("issuer_id_hash", ""))


def _str_list(raw: object) -> tuple[str, ...]:
    if isinstance(raw, list):
        return tuple(str(item) for item in cast("list[object]", raw))
    return ()
