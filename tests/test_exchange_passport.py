# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportCallIssue=false
"""Batch 3: Agent Assurance Passport (evidence, posture, minting, verification, revocation)."""

from __future__ import annotations

from codetrials.exchange import passport as pp
from codetrials.exchange.authority import AuthorityEnvelope
from codetrials.exchange.privacy import assert_exchange_public_artifact, find_raw_exchange_keys
from codetrials.exchange.schemas import validate_artifact


def _authority(status: str = "valid", caps: tuple[str, ...] = (
    "repository_read", "pull_request_review", "repository_write")) -> AuthorityEnvelope:
    return AuthorityEnvelope(
        principal_category="organization", agent_subject_hash="sha256:agent",
        capability_categories=caps, resource_scope_bucket="single_repository",
        delegation_depth_bucket="direct", revocation_status="active",
        authority_status=status, reason_codes=("EXCHANGE_AUTHORITY_VALID",))


def _healthy_evidence() -> tuple[pp.EvidenceSource, ...]:
    return (
        pp.EvidenceSource("contract", "healthy", "fresh"),
        pp.EvidenceSource("identity", "healthy", "current"),
        pp.EvidenceSource("trust", "healthy", "fresh"),
    )


def _spec(**over: object) -> pp.PassportInput:
    base = {
        "passport_id": "p-1", "subject_hash": "sha256:agent", "issuer_hash": "sha256:issuer",
        "authority": _authority(), "evidence": _healthy_evidence(),
        "audience_hash": "sha256:audience", "revocation_handle_hash": "sha256:handle",
    }
    base.update(over)
    return pp.PassportInput(**base)  # type: ignore[arg-type]


def test_healthy_posture_admits() -> None:
    posture = pp.compile_posture(_healthy_evidence(), _authority())
    assert posture.posture == "healthy"
    assert "repository_read" in posture.approved_categories
    assert "EXCHANGE_PASSPORT_VALID" in posture.reason_codes


def test_breached_blocking_source_blocks() -> None:
    evidence = (pp.EvidenceSource("contract", "breached", "fresh"),
                pp.EvidenceSource("identity", "healthy", "fresh"),
                pp.EvidenceSource("trust", "healthy", "fresh"))
    posture = pp.compile_posture(evidence, _authority())
    assert posture.posture == "blocked"
    assert "EXCHANGE_ASSURANCE_BREACHED" in posture.reason_codes
    assert posture.approved_categories == ()


def test_stale_evidence_is_insufficient() -> None:
    evidence = (pp.EvidenceSource("contract", "healthy", "stale"),
                pp.EvidenceSource("identity", "healthy", "fresh"),
                pp.EvidenceSource("trust", "healthy", "fresh"))
    posture = pp.compile_posture(evidence, _authority())
    assert posture.posture == "insufficient_evidence"
    assert "EXCHANGE_EVIDENCE_STALE" in posture.reason_codes


def test_degraded_requires_approval_for_elevated() -> None:
    evidence = (pp.EvidenceSource("contract", "degraded", "fresh"),
                pp.EvidenceSource("identity", "healthy", "fresh"),
                pp.EvidenceSource("trust", "healthy", "fresh"))
    posture = pp.compile_posture(evidence, _authority())
    assert posture.posture == "restricted"
    assert "repository_read" in posture.approved_categories
    assert "repository_write" in posture.approval_required_categories


def test_invalid_authority_blocks() -> None:
    posture = pp.compile_posture(_healthy_evidence(), _authority(status="insufficient"))
    assert posture.posture == "blocked"
    assert "EXCHANGE_AUTHORITY_INSUFFICIENT" in posture.reason_codes


def test_mint_and_verify_roundtrip() -> None:
    passport = pp.mint_passport(_spec())
    assert validate_artifact("passport", passport)["valid"]
    assert find_raw_exchange_keys(passport) == []
    assert_exchange_public_artifact(passport, source="passport.json")
    result = pp.verify_passport(passport, trusted_issuers=("sha256:issuer",))
    assert result.passport_status == "valid"
    assert result.posture == "healthy"
    assert "repository_read" in result.approved_categories


def test_tamper_detection() -> None:
    passport = pp.mint_passport(_spec())
    passport["capability_posture"] = {
        "posture": "healthy", "approved_categories": ["secret_access"]}
    assert pp.verify_passport(passport).passport_status == "tampered"


def test_expiry_and_revocation() -> None:
    expired = pp.mint_passport(_spec(expires_at="2020-01-01T00:00:00Z"))
    assert pp.verify_passport(expired).passport_status == "expired"

    passport = pp.mint_passport(_spec())
    revoked = pp.verify_passport(passport, revoked_handles=("sha256:handle",))
    assert revoked.passport_status == "revoked"
    assert "EXCHANGE_PASSPORT_REVOKED" in revoked.reason_codes


def test_untrusted_issuer_rejected() -> None:
    passport = pp.mint_passport(_spec())
    result = pp.verify_passport(passport, trusted_issuers=("sha256:other",))
    assert "EXCHANGE_ISSUER_UNTRUSTED" in result.reason_codes


def test_revocation_record_is_source_free() -> None:
    record = pp.build_revocation(revocation_handle_hash="sha256:handle")
    assert validate_artifact("revocation", record)["valid"]
    assert_exchange_public_artifact(record, source="revocation.json")
