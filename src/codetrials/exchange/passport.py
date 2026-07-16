"""Agent Assurance Passport: evidence, eligibility, posture, signing, revocation (Trials 017-022).

The Assurance Passport answers a question identity and authority cannot: *is this agent currently
trustworthy enough to admit?* It composes existing CodeTrials assurance evidence (contracts,
identity health, MCP trust, exposure, change control, live behaviour, gateway, control tower) into a
source-free posture, mints a short-lived signed passport, and verifies it later. CodeTrials never
re-implements the underlying detectors and never issues an exact "safe agent" score, a security
guarantee, or a compliance certification. Passports carry buckets, statuses, and reason codes only.
Fails closed: missing, stale, breached, expired, revoked, or tampered evidence never admits.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import cast

from codetrials.exchange.authority import AuthorityEnvelope
from codetrials.exchange.common import hash_obj, sign_canonical, verify_signature
from codetrials.exchange.reasons import (
    ASSURANCE_SOURCES,
    CAPABILITY_CATEGORIES,
    FRESHNESS_BUCKETS,
)

# Freshness buckets that are too old to support admission.
_INSUFFICIENT_FRESHNESS: frozenset[str] = frozenset({"stale", "expired", "missing", "unknown"})
# Evidence statuses.
_EVIDENCE_STATUSES: frozenset[str] = frozenset({"healthy", "degraded", "breached", "missing"})
# Sources whose breach blocks the whole passport unless overridden per-source.
_DEFAULT_BLOCKING: frozenset[str] = frozenset({"contract", "identity", "trust"})


@dataclass(frozen=True, slots=True)
class EvidenceSource:
    """A single source-free assurance evidence summary drawn from an existing CodeTrials system."""

    source: str
    status: str = "missing"
    freshness: str = "unknown"
    blocking: bool | None = None

    def normalized(self) -> EvidenceSource:
        source = self.source if self.source in ASSURANCE_SOURCES else "trust"
        status = self.status if self.status in _EVIDENCE_STATUSES else "missing"
        freshness = self.freshness if self.freshness in FRESHNESS_BUCKETS else "unknown"
        return EvidenceSource(source=source, status=status, freshness=freshness,
                              blocking=self.blocking)

    def is_blocking(self) -> bool:
        return self.source in _DEFAULT_BLOCKING if self.blocking is None else self.blocking

    def to_public_dict(self) -> dict[str, object]:
        return {"source": self.source, "status": self.status, "freshness": self.freshness,
                "blocking": self.is_blocking()}


@dataclass(frozen=True, slots=True)
class CapabilityPosture:
    posture: str
    approved_categories: tuple[str, ...]
    approval_required_categories: tuple[str, ...]
    blocked_categories: tuple[str, ...]
    reason_codes: tuple[str, ...] = ()

    def to_public_dict(self) -> dict[str, object]:
        return {
            "posture": self.posture,
            "approved_categories": list(self.approved_categories),
            "approval_required_categories": list(self.approval_required_categories),
            "blocked_categories": list(self.blocked_categories),
            "reason_codes": list(self.reason_codes),
        }


@dataclass(frozen=True, slots=True)
class PassportVerification:
    passport_status: str
    posture: str
    subject_hash: str
    issuer_hash: str
    reason_codes: tuple[str, ...] = ()
    approved_categories: tuple[str, ...] = ()
    approval_required_categories: tuple[str, ...] = ()
    audience_hash: str = "unknown"

    def to_public_dict(self) -> dict[str, object]:
        return {
            "passport_status": self.passport_status,
            "posture": self.posture,
            "subject_hash": self.subject_hash,
            "issuer_hash": self.issuer_hash,
            "approved_categories": list(self.approved_categories),
            "approval_required_categories": list(self.approval_required_categories),
            "reason_codes": list(self.reason_codes),
        }


# High-risk capabilities that require explicit human approval whenever posture is not healthy.
_ELEVATED_CAPABILITIES: frozenset[str] = frozenset({
    "repository_write", "workflow_modify", "merge_request", "secret_access", "deploy_trigger",
    "release_approval", "artifact_publish"})


def compile_posture(
    evidence: Sequence[EvidenceSource], authority: AuthorityEnvelope,
) -> CapabilityPosture:
    """Compile source-free posture from composed evidence and covered authority. Fails closed."""
    sources = [item.normalized() for item in evidence]
    reason_codes: list[str] = []
    covered = tuple(c for c in authority.capability_categories if c in CAPABILITY_CATEGORIES)

    breached_blocking = any(s.status == "breached" and s.is_blocking() for s in sources)
    stale = any(s.freshness in _INSUFFICIENT_FRESHNESS for s in sources) or not sources
    degraded = any(s.status in ("degraded", "breached") for s in sources)
    missing_required = (
        {"contract", "identity", "trust"} - {s.source for s in sources if s.status != "missing"})

    if authority.authority_status != "valid":
        reason_codes.append("EXCHANGE_AUTHORITY_INSUFFICIENT")
        return CapabilityPosture("blocked", (), (), covered, tuple(reason_codes))
    if breached_blocking:
        reason_codes.append("EXCHANGE_ASSURANCE_BREACHED")
        return CapabilityPosture("blocked", (), (), covered, tuple(reason_codes))
    if missing_required or stale:
        reason_codes.append(
            "EXCHANGE_EVIDENCE_STALE" if stale else "EXCHANGE_INSUFFICIENT_EVIDENCE")
        return CapabilityPosture(
            "insufficient_evidence", (), covered, (), tuple(reason_codes))

    approved: list[str] = []
    approval_required: list[str] = []
    for capability in covered:
        if degraded and capability in _ELEVATED_CAPABILITIES:
            approval_required.append(capability)
        else:
            approved.append(capability)
    posture = "restricted" if degraded else "healthy"
    if approval_required:
        reason_codes.append("EXCHANGE_APPROVAL_REQUIRED")
        posture = "approval_required" if posture == "healthy" else posture
    reason_codes.append("EXCHANGE_PASSPORT_VALID")
    return CapabilityPosture(
        posture, tuple(approved), tuple(approval_required), (), tuple(reason_codes))


def evidence_manifest_hash(evidence: Sequence[EvidenceSource]) -> str:
    """Deterministic manifest hash over the composed, normalized evidence summaries."""
    manifest = [item.normalized().to_public_dict()
                for item in sorted(evidence, key=lambda s: s.source)]
    return hash_obj(manifest)


@dataclass(frozen=True, slots=True)
class PassportInput:
    passport_id: str
    subject_hash: str
    issuer_hash: str
    authority: AuthorityEnvelope
    evidence: tuple[EvidenceSource, ...]
    audience_hash: str = "unknown"
    revocation_handle_hash: str = ""
    issued_at: str = "2026-08-01T12:00:00Z"
    expires_at: str = "2026-08-01T12:10:00Z"
    contract_status: str = "healthy"
    reason_codes: tuple[str, ...] = field(default_factory=tuple)


def mint_passport(spec: PassportInput) -> dict[str, object]:
    """Compose evidence, compile posture, and mint a short-lived signed Assurance Passport."""
    posture = compile_posture(spec.evidence, spec.authority)
    payload: dict[str, object] = {
        "schema_version": "1.0",
        "passport_id": spec.passport_id,
        "subject": {"agent_id_hash": spec.subject_hash},
        "issuer": {"issuer_id_hash": spec.issuer_hash},
        "authority": {
            "authority_format": "verified",
            "resource_scope_bucket": spec.authority.resource_scope_bucket,
            "delegation_depth_bucket": spec.authority.delegation_depth_bucket,
        },
        "assurance": {
            "contract_status": spec.contract_status,
            "evidence_sources": [item.normalized().to_public_dict() for item in spec.evidence],
        },
        "capability_posture": posture.to_public_dict(),
        "evidence": {
            "passport_manifest_hash": evidence_manifest_hash(spec.evidence),
            "source_count": len(spec.evidence),
        },
        "validity": {
            "issued_at": spec.issued_at,
            "expires_at": spec.expires_at,
            "audience_hash": spec.audience_hash,
            "revocation_handle_hash": spec.revocation_handle_hash,
        },
        "reason_codes": list(dict.fromkeys((*posture.reason_codes, *spec.reason_codes))),
        "label": "local_demo",
        "privacy": "source-free assurance passport; buckets, statuses, and hashes only",
        "limitations": [
            "passport_composes_existing_assurance_not_a_safe_agent_score",
            "no_security_guarantee_or_compliance_certification",
        ],
    }
    payload["signature"] = sign_canonical(payload)
    return payload


def verify_passport(
    passport: object,
    *,
    now: str = "2026-08-01T12:05:00Z",
    trusted_issuers: tuple[str, ...] = (),
    revoked_handles: tuple[str, ...] = (),
    revoked_subjects: tuple[str, ...] = (),
) -> PassportVerification:
    """Verify a minted passport source-free: signature, expiry, revocation, posture.

    Fails closed on any error.
    """
    if not isinstance(passport, dict):
        return PassportVerification(
            "tampered", "blocked", "unknown", "unknown", ("EXCHANGE_PASSPORT_TAMPERED",))
    data: dict[str, object] = cast("dict[str, object]", passport)
    subject_hash = _nested_str(data, "subject", "agent_id_hash")
    issuer_hash = _nested_str(data, "issuer", "issuer_id_hash")
    posture_block = data.get("capability_posture")
    posture = _str(posture_block, "posture", default="blocked")
    approved = _str_list(posture_block, "approved_categories")
    approval_required = _str_list(posture_block, "approval_required_categories")
    audience_hash = _str(data.get("validity"), "audience_hash", default="unknown")

    def _fail(status: str, *codes: str) -> PassportVerification:
        return PassportVerification(status, "blocked", subject_hash, issuer_hash, codes)

    # Signature / tamper.
    signature = data.get("signature")
    signed = {k: v for k, v in data.items() if k != "signature"}
    if not isinstance(signature, str) or not verify_signature(signed, signature):
        return _fail("tampered", "EXCHANGE_PASSPORT_TAMPERED")

    # Issuer pinning.
    if trusted_issuers and issuer_hash not in trusted_issuers:
        return _fail("revoked", "EXCHANGE_ISSUER_UNTRUSTED")

    validity = data.get("validity")
    expires_at = _str(validity, "expires_at")
    handle = _str(validity, "revocation_handle_hash")

    # Revocation (by handle or subject).
    if (handle and handle in revoked_handles) or subject_hash in revoked_subjects:
        return _fail("revoked", "EXCHANGE_PASSPORT_REVOKED")

    # Expiry.
    if not expires_at or now >= expires_at:
        return _fail("expired", "EXCHANGE_PASSPORT_EXPIRED")

    if posture in ("blocked",):
        return _fail("insufficient_evidence", "EXCHANGE_ASSURANCE_BREACHED")
    if posture == "insufficient_evidence":
        return PassportVerification(
            "insufficient_evidence", posture, subject_hash, issuer_hash,
            ("EXCHANGE_EVIDENCE_STALE",))

    return PassportVerification(
        "valid", posture, subject_hash, issuer_hash, ("EXCHANGE_PASSPORT_VALID",), approved,
        approval_required, audience_hash)


def build_revocation(
    *, revocation_handle_hash: str, target_kind: str = "passport",
    revoked_at: str = "2026-08-01T12:06:00Z", reason_code: str = "EXCHANGE_PASSPORT_REVOKED",
) -> dict[str, object]:
    """Build a signed, source-free revocation record for a passport handle or subject."""
    record: dict[str, object] = {
        "schema_version": "1.0",
        "revocation_handle_hash": revocation_handle_hash,
        "target_kind": (
            target_kind if target_kind in ("passport", "subject", "issuer") else "passport"),
        "revoked_at": revoked_at,
        "reason_code": reason_code,
        "label": "local_demo",
    }
    record["signature"] = sign_canonical(record)
    return record


def _nested_str(data: dict[str, object], outer: str, inner: str) -> str:
    return _str(data.get(outer), inner, default="unknown")


def _str(block: object, key: str, *, default: str = "") -> str:
    if isinstance(block, dict):
        value = cast("dict[str, object]", block).get(key)
        if value is not None and not isinstance(value, (dict, list)):
            return str(value)
    return default


def _str_list(block: object, key: str) -> tuple[str, ...]:
    if isinstance(block, dict):
        raw = cast("dict[str, object]", block).get(key)
        if isinstance(raw, list):
            return tuple(str(item) for item in cast("list[object]", raw))
    return ()
