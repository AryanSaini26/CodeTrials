# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportCallIssue=false, reportOperatorIssue=false
"""v4.3 Phase 3: policy v2, admission evaluator, receipts, permits, replay/revocation."""

from __future__ import annotations

from codetrials.exchange import (
    evidence_manifest,
    issuers,
    passport_v2,
    permits_v2,
    policy_v2,
    receipts_v2,
    signing,
    trust_bundle,
)
from codetrials.exchange.admission_v2 import AdmissionRequestV2, evaluate_admission
from codetrials.exchange.common import hash_obj
from codetrials.exchange.delegation import DelegatedAuthority
from codetrials.exchange.evidence_manifest import EvidenceEntry
from codetrials.exchange.permits_v2 import PermitClaims
from codetrials.exchange.privacy import assert_exchange_public_artifact
from codetrials.exchange.replay import (
    PostureEvent,
    ReplayLedger,
    RevocationStore,
    apply_posture_event,
)

_ISSUER = "vendor-a"
_AUDIENCE = "enterprise-github"


def _signer():
    return signing.dev_signer(bytes(range(32)))


def _manifest():
    return evidence_manifest.build_manifest([
        EvidenceEntry("identity", "sha256:id", freshness_status="fresh"),
        EvidenceEntry("change", "sha256:ch", freshness_status="fresh"),
        EvidenceEntry("contract", "sha256:co", freshness_status="fresh"),
        EvidenceEntry("mcp_trust", "sha256:mcp", freshness_status="fresh"),
    ])


def _authority(**over):
    base = {
        "sponsor_category": "organization", "delegator_category": "service", "vendor_id": _ISSUER,
        "agent_subject_hash": "sha256:agent", "task_category": "code_review",
        "resource_category": "repository",
        "granted_scopes": ("repository_read", "pull_request_review", "mcp_tool_call"),
    }
    base.update(over)
    return DelegatedAuthority(**base)


def _passport(signer, profiles=("github_metadata_read", "mcp_read_only_tool"),
              statuses=None, manifest=None, **over):
    manifest = manifest or _manifest()
    spec_kwargs = {
        "passport_id": "p-1", "issuer_id": _ISSUER,
        "subject": passport_v2.PassportSubject("sha256:agent", "coding_agent", "sha256:rel"),
        "authority": _authority(), "evidence_manifest": manifest,
        "assurance_profiles": profiles,
        "objective_statuses": statuses or {"agent_authorization": "met"},
    }
    spec_kwargs.update(over)
    return passport_v2.mint_passport(passport_v2.PassportSpec(**spec_kwargs), signer)


def _bundle(signer):
    metadata = issuers.build_issuer_metadata(
        issuer_id=_ISSUER, display_category="vendor", provider=signer)
    return trust_bundle.import_issuer(trust_bundle.TrustBundle(bundle_id="ent-1"), metadata)


def _request(profile="github_metadata_read", resource="repository", **over):
    base = {
        "request_id": "req-1", "audience": _AUDIENCE, "action_category": "read",
        "action_profile": profile, "resource_category": resource,
        "resource_category_hash": hash_obj({"r": resource}), "issuer_id": _ISSUER,
        "key_id": _signer().key_id(), "algorithm": "ed25519",
    }
    base.update(over)
    return AdmissionRequestV2(**base)


def test_policy_v2_validation_and_conflict_detection() -> None:
    policy = policy_v2.default_policy_v2(_AUDIENCE, _ISSUER)
    ok, errors = policy_v2.validate_policy(policy)
    assert ok, errors
    # default admit is rejected.
    assert not policy_v2.validate_policy(
        policy_v2.RelyingPartyPolicyV2("p", "a", default_decision="admit"))[0]
    # conflicting rules for the same key are rejected.
    conflicted = policy_v2.RelyingPartyPolicyV2(
        "p", "a", rules=(
            policy_v2.PolicyRuleV2("mcp_read_only_tool", "admit"),
            policy_v2.PolicyRuleV2("mcp_read_only_tool", "refuse")))
    assert not policy_v2.validate_policy(conflicted)[0]
    assert policy_v2.compile_policy(policy)["valid"]


def test_admission_admits_read_only() -> None:
    signer = _signer()
    decision = evaluate_admission(
        _request("github_metadata_read"), passport_envelope=_passport(signer),
        bundle=_bundle(signer), policy=policy_v2.default_policy_v2(_AUDIENCE, _ISSUER),
        authority=_authority(), manifest=_manifest())
    assert decision.decision == "admit", decision.reason_codes
    assert_exchange_public_artifact(decision.to_public_dict(), source="decision.json")


def test_admission_refuses_workflow_change_not_in_passport() -> None:
    signer = _signer()
    # Passport supports only read; request a workflow change.
    decision = evaluate_admission(
        _request("github_workflow_change"),
        passport_envelope=_passport(signer, profiles=("github_metadata_read",)),
        bundle=_bundle(signer), policy=policy_v2.default_policy_v2(_AUDIENCE, _ISSUER),
        authority=_authority(), manifest=_manifest())
    assert decision.decision == "refuse"
    assert "EXCHANGE_ACTION_PROFILE_MISMATCH" in decision.reason_codes


def test_admission_attack_matrix() -> None:
    signer = _signer()
    policy = policy_v2.default_policy_v2(_AUDIENCE, _ISSUER)
    # Wrong audience.
    assert evaluate_admission(
        _request(audience="other"), passport_envelope=_passport(signer), bundle=_bundle(signer),
        policy=policy, authority=_authority(), manifest=_manifest()).decision == "refuse"
    # Unknown issuer key (bundle from a different signer).
    other = signing.dev_signer(bytes(range(1, 33)))
    assert evaluate_admission(
        _request(), passport_envelope=_passport(signer), bundle=_bundle(other), policy=policy,
        authority=_authority(), manifest=_manifest()).decision == "refuse"
    # Expired passport -> insufficient_evidence.
    exp = _passport(signer, expires_at="2020-01-01T00:00:00Z")
    assert evaluate_admission(
        _request(), passport_envelope=exp, bundle=_bundle(signer), policy=policy,
        authority=_authority(), manifest=_manifest()).decision == "insufficient_evidence"
    # Revoked passport.
    rev = RevocationStore().with_passport("p-1")
    assert evaluate_admission(
        _request(), passport_envelope=_passport(signer), bundle=_bundle(signer), policy=policy,
        authority=_authority(), manifest=_manifest(), revocations=rev).decision == "refuse"


def test_admission_is_deterministic() -> None:
    signer = _signer()
    passport = _passport(signer)
    args = dict(passport_envelope=passport, bundle=_bundle(signer),
                policy=policy_v2.default_policy_v2(_AUDIENCE, _ISSUER),
                authority=_authority(), manifest=_manifest())
    a = evaluate_admission(_request(), **args)
    b = evaluate_admission(_request(), **args)
    assert a.decision == b.decision and a.reason_codes == b.reason_codes


def test_receipt_v2_roundtrip_and_not_a_permit() -> None:
    signer = _signer()  # enterprise signer for receipts
    spec = receipts_v2.ReceiptSpec(
        receipt_id="rc-1", admission_request_hash="sha256:req", subject_agent_hash="sha256:agent",
        passport_hash="sha256:pp", evidence_manifest_hash="sha256:ev", policy_hash="sha256:pol",
        action_category="read", resource_category_hash="sha256:res", decision="admit",
        reason_codes=("EXCHANGE_PASSPORT_VALID",), relying_party_issuer="enterprise")
    receipt = receipts_v2.build_receipt(spec, signer)
    verified = receipts_v2.verify_receipt(receipt, signer.verifier_only())
    assert verified.ok and verified.decision == "admit"
    # A receipt cannot be verified as a permit (different token/type surface).
    assert permits_v2.verify_permit(
        receipt, signer, audience="x", issuer="y", action_profile="z",
        resource_hash="w").permit_status == "wrong_type"


def test_permit_binding_and_replay() -> None:
    signer = _signer()
    claims = PermitClaims(
        iss="enterprise", sub="sha256:agent", aud=_AUDIENCE, jti="jti-1",
        iat="2026-08-01T12:05:00Z", nbf="2026-08-01T12:05:00Z", exp="2026-08-01T12:07:00Z",
        passport_hash="sha256:pp", policy_hash="sha256:pol", action_profile="github_metadata_read",
        resource_hash=hash_obj({"r": "repository"}), scope=("repository_read",))
    permit = permits_v2.issue_permit(claims, signer)
    good = permits_v2.verify_permit(
        permit, signer, audience=_AUDIENCE, issuer="enterprise",
        action_profile="github_metadata_read", resource_hash=hash_obj({"r": "repository"}))
    assert good.ok
    # Wrong resource / wrong profile fail as mismatch.
    assert permits_v2.verify_permit(
        permit, signer, audience=_AUDIENCE, issuer="enterprise",
        action_profile="github_metadata_read",
        resource_hash=hash_obj({"r": "other"})).permit_status == "mismatch"
    # Expired.
    assert permits_v2.verify_permit(
        permit, signer, audience=_AUDIENCE, issuer="enterprise",
        action_profile="github_metadata_read", resource_hash=hash_obj({"r": "repository"}),
        now="2099-01-01T00:00:00Z").permit_status == "expired"
    # Single-use replay ledger: second consume fails.
    ledger = ReplayLedger()
    assert ledger.consume("jti-1", max_use=1)
    assert not ledger.consume("jti-1", max_use=1)


def test_replay_ledger_persists(tmp_path) -> None:
    path = tmp_path / "replay.json"
    ledger = ReplayLedger(path=path)
    assert ledger.consume("jti-x")
    # A fresh ledger from the same file remembers the consumption (restart-safe).
    reloaded = ReplayLedger(path=path)
    assert reloaded.is_consumed("jti-x")


def test_posture_event_revokes_passport() -> None:
    event = PostureEvent("assurance_objective_breach", "sha256:agent")
    assert event.invalidates()
    revocations = apply_posture_event(RevocationStore(), event, passport_id="p-1")
    assert "p-1" in revocations.revoked_passport_ids
    assert_exchange_public_artifact(revocations.to_public_dict(), source="revocations.json")
