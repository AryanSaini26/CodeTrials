"""Assurance Passport v2 — public-key-signed, evidence-bound (v4.3, Trials 011 + 015).

Passport v2 binds an agent identity and its delegated authority to *current* CodeTrials evidence and
wraps the whole thing in a public-key Envelope v2, so an enterprise can verify it with only the
vendor's public key. It carries objective statuses (``met``/``at_risk``/``breached``/
``insufficient_evidence``/``not_applicable``) and action assurance profiles — never an A-F grade or
an exact "safe agent" score. Public fields are source-free. Verification checks signature, version,
time bounds, and revocation; the deeper evidence/authority/profile checks belong to the admission
evaluator (Phase 3). A compatibility reader adapts legacy v1 passports.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import cast

from codetrials.exchange import envelope
from codetrials.exchange.common import hash_obj
from codetrials.exchange.delegation import DelegatedAuthority
from codetrials.exchange.privacy import assert_exchange_public_artifact
from codetrials.exchange.signing import SigningProvider

PASSPORT_V2_VERSION = "2.0"
_OBJECTIVE_STATUSES: frozenset[str] = frozenset({
    "met", "at_risk", "breached", "insufficient_evidence", "not_applicable"})


def _empty_str_map() -> dict[str, str]:
    return {}


def _empty_obj_map() -> dict[str, object]:
    return {}


@dataclass(frozen=True, slots=True)
class PassportSubject:
    agent_id_hash: str
    agent_category: str
    release_digest: str

    def to_public_dict(self) -> dict[str, object]:
        return {"agent_id_hash": self.agent_id_hash, "agent_category": self.agent_category,
                "release_digest": self.release_digest}


@dataclass(frozen=True, slots=True)
class PassportSpec:
    passport_id: str
    issuer_id: str
    subject: PassportSubject
    authority: DelegatedAuthority
    evidence_manifest: dict[str, object]
    assurance_profiles: tuple[str, ...]
    objective_statuses: dict[str, str]
    evidence_freshness: dict[str, str] = field(default_factory=_empty_str_map)
    issued_at: str = "2026-08-01T12:00:00Z"
    valid_from: str = "2026-08-01T12:00:00Z"
    expires_at: str = "2026-08-01T12:10:00Z"
    revocation_ref: str = ""
    provenance: str = "local_demo"


def passport_payload(spec: PassportSpec) -> dict[str, object]:
    """Build the source-free passport payload (the body wrapped by the signed envelope)."""
    statuses = {k: (v if v in _OBJECTIVE_STATUSES else "insufficient_evidence")
                for k, v in spec.objective_statuses.items()}
    payload: dict[str, object] = {
        "schema_version": PASSPORT_V2_VERSION,
        "passport_id": spec.passport_id,
        "issuer_id": spec.issuer_id,
        "subject": spec.subject.to_public_dict(),
        "authority_hash": spec.authority.authority_hash(),
        "evidence_manifest_hash": str(spec.evidence_manifest.get("manifest_hash", "")),
        "assurance_profiles": list(spec.assurance_profiles),
        "objective_statuses": statuses,
        "evidence_freshness": dict(spec.evidence_freshness),
        "issued_at": spec.issued_at,
        "valid_from": spec.valid_from,
        "expires_at": spec.expires_at,
        "revocation_ref": spec.revocation_ref,
        "privacy_profile": "source_free",
        "provenance": spec.provenance,
        "limitations": [
            "objective statuses and profiles only; never an exact safe-agent score or A-F grade",
            "verified against the enterprise's own trust bundle; not a certification",
        ],
        "label": "local_demo",
    }
    assert_exchange_public_artifact(payload, source="assurance-passport-v2.json")
    return payload


def mint_passport(spec: PassportSpec, provider: SigningProvider) -> dict[str, object]:
    """Mint a public-key-signed Assurance Passport v2 (payload wrapped in an Envelope v2)."""
    payload = passport_payload(spec)
    return envelope.wrap("assurance_passport", payload, provider)


@dataclass(frozen=True, slots=True)
class PassportVerification:
    passport_status: str
    reason_codes: tuple[str, ...]
    passport_id: str = ""
    issuer_id: str = ""
    subject_hash: str = ""
    assurance_profiles: tuple[str, ...] = ()
    objective_statuses: dict[str, str] = field(default_factory=_empty_str_map)
    evidence_manifest_hash: str = ""
    authority_hash: str = ""
    payload: dict[str, object] = field(default_factory=_empty_obj_map)

    @property
    def ok(self) -> bool:
        return self.passport_status == "valid"

    def to_public_dict(self) -> dict[str, object]:
        return {
            "passport_status": self.passport_status,
            "passport_id": self.passport_id,
            "issuer_id": self.issuer_id,
            "subject_hash": self.subject_hash,
            "assurance_profiles": list(self.assurance_profiles),
            "objective_statuses": dict(self.objective_statuses),
            "reason_codes": list(self.reason_codes),
        }


def verify_passport(
    envelope_obj: object,
    provider: SigningProvider,
    *,
    now: str = "2026-08-01T12:05:00Z",
    revoked_refs: tuple[str, ...] = (),
    revoked_passport_ids: tuple[str, ...] = (),
) -> PassportVerification:
    """Verify a Passport v2: signature/type, version, time bounds, revocation. Fails closed."""
    payload = envelope.open_verified(envelope_obj, provider, expected_type="assurance_passport")
    if payload is None:
        return PassportVerification("tampered", ("EXCHANGE_SIGNATURE_INVALID",))
    if str(payload.get("schema_version")) != PASSPORT_V2_VERSION:
        return PassportVerification("unsupported_version",
                                    ("EXCHANGE_ARTIFACT_VERSION_UNSUPPORTED",))

    passport_id = str(payload.get("passport_id", ""))
    issuer_id = str(payload.get("issuer_id", ""))
    subject = payload.get("subject")
    subject_hash = str(cast("dict[str, object]", subject).get("agent_id_hash", "")) if isinstance(
        subject, dict) else ""
    profiles = _str_tuple(payload.get("assurance_profiles"))
    statuses = _str_map(payload.get("objective_statuses"))
    manifest_hash = str(payload.get("evidence_manifest_hash", ""))
    authority_hash = str(payload.get("authority_hash", ""))
    revocation_ref = str(payload.get("revocation_ref", ""))

    def _result(status: str, *codes: str) -> PassportVerification:
        return PassportVerification(
            status, codes, passport_id=passport_id, issuer_id=issuer_id,
            subject_hash=subject_hash, assurance_profiles=profiles, objective_statuses=statuses,
            evidence_manifest_hash=manifest_hash, authority_hash=authority_hash, payload=payload)

    if passport_id in revoked_passport_ids or (revocation_ref and revocation_ref in revoked_refs):
        return _result("revoked", "EXCHANGE_PASSPORT_REVOKED")
    valid_from = str(payload.get("valid_from", "0000-01-01T00:00:00Z"))
    expires_at = str(payload.get("expires_at", "9999-12-31T00:00:00Z"))
    if now < valid_from:
        return _result("not_yet_valid", "EXCHANGE_PASSPORT_NOT_YET_VALID")
    if now >= expires_at:
        return _result("expired", "EXCHANGE_PASSPORT_EXPIRED")
    return _result("valid", "EXCHANGE_PASSPORT_VALID")


def is_passport_v2(envelope_obj: object) -> bool:
    return envelope.payload_of(envelope_obj, expected_type="assurance_passport") is not None


def migrate_v1(v1_passport: object) -> dict[str, object]:
    """Adapt a legacy v1 (HMAC, inline-signature) passport into a source-free v2-shaped reading.

    The result is clearly marked ``migrated_from: v1`` and is **not** re-signed with a private key;
    it preserves provenance so a converted legacy artifact is always identifiable.
    """
    if not isinstance(v1_passport, dict):
        return {"schema_version": PASSPORT_V2_VERSION, "migrated_from": "v1",
                "reason_codes": ["EXCHANGE_ARTIFACT_VERSION_UNSUPPORTED"]}
    data = cast("dict[str, object]", v1_passport)
    posture = data.get("capability_posture")
    approved = _str_tuple(cast("dict[str, object]", posture).get("approved_categories")) if (
        isinstance(posture, dict)) else ()
    subject = data.get("subject")
    subject_hash = str(cast("dict[str, object]", subject).get("agent_id_hash", "")) if isinstance(
        subject, dict) else ""
    migrated: dict[str, object] = {
        "schema_version": PASSPORT_V2_VERSION,
        "migrated_from": "v1",
        "passport_id": str(data.get("passport_id", "")),
        "subject": {"agent_id_hash": subject_hash, "agent_category": "unknown",
                    "release_digest": ""},
        "assurance_profiles": list(approved),
        "objective_statuses": {},
        "provenance": "migrated_local",
        "authority_hash": hash_obj({"migrated": subject_hash}),
        "evidence_manifest_hash": "",
        "label": "local_demo",
        "limitations": ["migrated from a v1 HMAC passport; re-mint with a private key to sign it"],
    }
    assert_exchange_public_artifact(migrated, source="assurance-passport-migrated.json")
    return migrated


def _str_tuple(value: object) -> tuple[str, ...]:
    if isinstance(value, list):
        return tuple(str(v) for v in cast("list[object]", value))
    return ()


def _str_map(value: object) -> dict[str, str]:
    if isinstance(value, dict):
        return {str(k): str(v) for k, v in cast("dict[object, object]", value).items()}
    return {}
