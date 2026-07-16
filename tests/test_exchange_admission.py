# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false
"""Batch 4: Admission engine, relying-party policy, replay, and Decision Receipts."""

from __future__ import annotations

from codetrials.exchange import admission as adm
from codetrials.exchange import policy as pol
from codetrials.exchange.authority import AuthorityEnvelope
from codetrials.exchange.credentials import IdentityResult
from codetrials.exchange.passport import PassportVerification
from codetrials.exchange.privacy import assert_exchange_public_artifact, find_raw_exchange_keys
from codetrials.exchange.schemas import validate_artifact


def _identity(status: str = "verified") -> IdentityResult:
    return IdentityResult(
        identity_status=status, subject_hash="sha256:agent", issuer_hash="sha256:issuer",
        trust_domain_hash="sha256:domain", credential_type="fixture", audience_status="valid",
        expiry_status="current", holder_binding="verified",
        reason_codes=("EXCHANGE_IDENTITY_VALID",))


def _authority(caps: tuple[str, ...] = ("repository_read", "repository_write"),
               status: str = "valid", depth: str = "direct") -> AuthorityEnvelope:
    return AuthorityEnvelope(
        principal_category="organization", agent_subject_hash="sha256:agent",
        capability_categories=caps, resource_scope_bucket="single_repository",
        delegation_depth_bucket=depth, revocation_status="active",
        authority_status=status, reason_codes=("EXCHANGE_AUTHORITY_VALID",))


def _passport(status: str = "valid", posture: str = "healthy",
              approved: tuple[str, ...] = ("repository_read",),
              approval_required: tuple[str, ...] = ("repository_write",)) -> PassportVerification:
    return PassportVerification(
        passport_status=status, posture=posture, subject_hash="sha256:agent",
        issuer_hash="sha256:issuer", reason_codes=("EXCHANGE_PASSPORT_VALID",),
        approved_categories=approved, approval_required_categories=approval_required)


def _request(capability: str = "repository_read", surface: str = "github",
             audience: str = "enterprise-github", nonce: str = "") -> adm.AdmissionRequest:
    return adm.AdmissionRequest(
        request_id="req-1", audience=audience, capability_category=capability,
        protected_surface=surface, nonce=nonce)


def _policy() -> pol.RelyingPartyPolicy:
    return pol.default_policy("enterprise-github")


def test_policy_validation_and_default_fail_closed() -> None:
    policy = _policy()
    ok, errors = pol.validate_policy(policy)
    assert ok, errors
    # default_decision allow is rejected
    bad = pol.RelyingPartyPolicy("p", "a", default_decision="allow")
    assert not pol.validate_policy(bad)[0]
    # unmatched request inherits deny
    result = pol.evaluate_policy(policy, capability="artifact_publish", surface="artifact_registry",
                                 posture="healthy")
    assert result.decision == "deny" and not result.matched


def test_allow_read_when_healthy() -> None:
    decision = adm.admit(_request(), identity=_identity(), authority=_authority(),
                         passport=_passport(), policy=_policy())
    assert decision.decision == "allow"
    assert validate_artifact("admission_decision", decision.to_public_dict())["valid"]
    assert validate_artifact("decision_receipt", decision.receipt)["valid"]
    assert adm.verify_receipt(decision.receipt)


def test_write_requires_approval() -> None:
    decision = adm.admit(_request(capability="repository_write"), identity=_identity(),
                         authority=_authority(), passport=_passport(), policy=_policy())
    assert decision.decision == "require_approval"
    assert "EXCHANGE_APPROVAL_REQUIRED" in decision.reason_codes


def test_secret_access_denied_by_policy() -> None:
    decision = adm.admit(
        _request(capability="secret_access", surface="internal_api"),
        identity=_identity(), authority=_authority(caps=("secret_access",)),
        passport=_passport(approved=("secret_access",), approval_required=()),
        policy=_policy())
    assert decision.decision == "deny"


def test_admission_attack_suite() -> None:
    # bad identity
    assert adm.admit(_request(), identity=_identity("invalid"), authority=_authority(),
                     passport=_passport(), policy=_policy()).decision == "deny"
    # authority does not cover capability
    assert adm.admit(_request(capability="repository_write"), identity=_identity(),
                     authority=_authority(caps=("repository_read",)), passport=_passport(),
                     policy=_policy()).decision == "deny"
    # tampered passport
    assert adm.admit(_request(), identity=_identity(), authority=_authority(),
                     passport=_passport(status="tampered"), policy=_policy()).decision == "deny"
    # expired passport -> insufficient
    assert adm.admit(_request(), identity=_identity(), authority=_authority(),
                     passport=_passport(status="expired"),
                     policy=_policy()).decision == "insufficient_evidence"
    # audience mismatch
    assert adm.admit(_request(audience="other"), identity=_identity(), authority=_authority(),
                     passport=_passport(), policy=_policy()).decision == "deny"
    # unknown capability
    assert adm.admit(_request(capability="magic"), identity=_identity(), authority=_authority(),
                     passport=_passport(), policy=_policy()).decision == "deny"


def test_replay_rejected() -> None:
    cache: set[str] = set()
    first = adm.admit(_request(nonce="n1"), identity=_identity(), authority=_authority(),
                     passport=_passport(), policy=_policy(), replay_cache=cache)
    assert first.decision == "allow"
    replay = adm.admit(_request(nonce="n1"), identity=_identity(), authority=_authority(),
                      passport=_passport(), policy=_policy(), replay_cache=cache)
    assert replay.decision == "deny"
    assert "EXCHANGE_REPLAY_DETECTED" in replay.reason_codes


def test_tampered_receipt_fails_verification() -> None:
    decision = adm.admit(_request(), identity=_identity(), authority=_authority(),
                         passport=_passport(), policy=_policy())
    receipt = dict(decision.receipt)
    receipt["decision"] = "deny"
    assert not adm.verify_receipt(receipt)


def test_decision_and_policy_are_source_free() -> None:
    decision = adm.admit(_request(), identity=_identity(), authority=_authority(),
                         passport=_passport(), policy=_policy())
    assert find_raw_exchange_keys(decision.to_public_dict()) == []
    assert_exchange_public_artifact(decision.to_public_dict(), source="decision.json")
    assert_exchange_public_artifact(_policy().to_public_dict(), source="policy.json")
