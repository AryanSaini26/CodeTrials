# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""Batch 2: Identity + authority verification, delegation, and attenuation."""

from __future__ import annotations

from codetrials.exchange import authority as authority_mod
from codetrials.exchange import credentials as cred
from codetrials.exchange.common import sign_canonical
from codetrials.exchange.privacy import assert_exchange_public_artifact, find_raw_exchange_keys


def _credential(**over: object) -> dict[str, object]:
    base: dict[str, object] = {
        "credential_type": "fixture",
        "subject_hash": "sha256:agent",
        "issuer_hash": "sha256:issuer",
        "trust_domain_hash": "sha256:domain",
        "algorithm": "codetrials-hmac",
        "audience": "enterprise-github",
        "expires_at": "2026-08-01T12:15:00Z",
        "not_before": "2026-08-01T12:00:00Z",
        "holder_binding": "verified",
        "key_id": "key-2026-01",
    }
    base.update(over)
    base["signature"] = sign_canonical({k: v for k, v in base.items() if k != "signature"})
    return base


def test_valid_credential_verifies() -> None:
    result = cred.verify_credential(
        _credential(), audience="enterprise-github", trusted_issuers=("sha256:issuer",))
    assert result.identity_status == "verified"
    assert "EXCHANGE_IDENTITY_VALID" in result.reason_codes
    public = result.to_public_dict()
    assert find_raw_exchange_keys(public) == []
    assert_exchange_public_artifact(public, source="identity.json")


def test_identity_attack_suite() -> None:
    # expired
    assert cred.verify_credential(
        _credential(expires_at="2026-08-01T12:04:00Z"),
        audience="enterprise-github").identity_status == "invalid"
    # wrong audience
    assert cred.verify_credential(
        _credential(audience="other"), audience="enterprise-github").audience_status == "mismatch"
    # wrong issuer (not in trusted set)
    r = cred.verify_credential(_credential(), audience="enterprise-github",
                               trusted_issuers=("sha256:someone-else",))
    assert "EXCHANGE_ISSUER_UNTRUSTED" in r.reason_codes
    # algorithm confusion / none
    assert cred.verify_credential(
        _credential(algorithm="none"), audience="enterprise-github").identity_status == "invalid"
    # missing holder binding
    bad_holder = _credential()
    bad_holder["holder_binding"] = "missing"
    bad_holder["signature"] = sign_canonical(
        {k: v for k, v in bad_holder.items() if k != "signature"})
    assert cred.verify_credential(
        bad_holder, audience="enterprise-github").holder_binding == "missing"
    # unsupported credential type
    assert cred.verify_credential(
        _credential(credential_type="magic"), audience="enterprise-github").identity_status == (
        "unsupported")
    # tampered signature
    tampered = _credential()
    tampered["signature"] = "0" * 64
    assert "EXCHANGE_PASSPORT_TAMPERED" in cred.verify_credential(
        tampered, audience="enterprise-github").reason_codes
    # revoked subject
    assert "EXCHANGE_PASSPORT_REVOKED" in cred.verify_credential(
        _credential(), audience="enterprise-github",
        revoked_subjects=("sha256:agent",)).reason_codes


def test_replay_protection() -> None:
    cache: set[str] = set()
    first = cred.verify_credential(
        _credential(nonce="n1"), audience="enterprise-github", replay_cache=cache)
    assert first.identity_status == "verified"
    replayed = cred.verify_credential(
        _credential(nonce="n1"), audience="enterprise-github", replay_cache=cache)
    assert "EXCHANGE_REPLAY_DETECTED" in replayed.reason_codes


def _authority(**over: object) -> dict[str, object]:
    base: dict[str, object] = {
        "authority_format": "external_grant",
        "principal_category": "organization",
        "agent_subject_hash": "sha256:agent",
        "capability_categories": ["repository_read", "pull_request_review"],
        "resource_scope_bucket": "single_repository",
        "delegation_depth_bucket": "direct",
        "expires_at": "2026-12-31T00:00:00Z",
        "revocation_status": "active",
    }
    base.update(over)
    return base


def test_authority_valid() -> None:
    envelope = authority_mod.normalize_authority(_authority())
    assert envelope.authority_status == "valid"
    assert authority_mod.covers_capability(envelope, "repository_read")
    assert not authority_mod.covers_capability(envelope, "workflow_modify")
    assert_exchange_public_artifact(envelope.to_public_dict(), source="authority.json")


def test_authority_failures() -> None:
    assert authority_mod.normalize_authority(
        _authority(expires_at="2020-01-01T00:00:00Z")).authority_status == "expired"
    assert authority_mod.normalize_authority(
        _authority(revocation_status="revoked")).authority_status == "revoked"
    assert authority_mod.normalize_authority(
        _authority(delegation_depth_bucket="excessive")).authority_status == "insufficient"


def test_delegation_scope_expansion_rejected() -> None:
    expanding = _authority(delegation_chain=[
        {"agent_subject_hash": "sha256:parent", "capability_categories": ["repository_read"]},
        {"agent_subject_hash": "sha256:agent",
         "capability_categories": ["repository_read", "workflow_modify"]}])
    envelope = authority_mod.normalize_authority(expanding)
    assert envelope.authority_status == "insufficient"


def test_capability_attenuation() -> None:
    parent = ("repository_read", "pull_request_review")
    requested = ("repository_read", "workflow_modify")
    assert authority_mod.attenuate(parent, requested) == ("repository_read",)
    # a child never gains more than its parent
    assert "workflow_modify" not in authority_mod.attenuate(parent, requested)


def test_signature_backend_labels_are_honest() -> None:
    assert cred.signature_backend("fixture") == "codetrials_hmac_verified"
    assert cred.signature_backend("spiffe_jwt") == "external_signature_delegated"
    assert cred.signature_backend("oidc") == "external_signature_delegated"
