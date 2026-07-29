from __future__ import annotations

from codetrials.exchange.permits_v2 import PermitClaims, issue_permit, verify_permit
from codetrials.exchange.receipts_v2 import ReceiptSpec, receipt_payload
from codetrials.exchange.signing import FixtureProvider
from codetrials.twin.envelope import (
    EnvelopeBindingContext,
    OperationalEnvelopeBuildRequest,
    VerificationBackendBinding,
    build_operational_envelope,
    envelope_invalidation_reasons,
    verify_operational_envelope,
)
from codetrials.twin.gateway import GateDecision, evaluate_verification_gate


def request() -> OperationalEnvelopeBuildRequest:
    return OperationalEnvelopeBuildRequest(
        model_hash="model-hash",
        snapshot_category="release_environment",
        snapshot_hash="snapshot-hash",
        property_hashes=("property-b", "property-a"),
        assumptions=("finite-agents",),
        bounds={"agents": 2, "retries": 1},
        transaction_plan_hash="plan-hash",
        participant_contract_hashes=("participant-b", "participant-a"),
        authority_hash="authority-hash",
        policy_hash="policy-hash",
        verification_backends=(
            VerificationBackendBinding(
                backend="native",
                result_hash="result-hash",
                verification_status="state_space_exhausted",
                completeness="exhausted",
            ),
        ),
        required_runtime_guards=("fencing-token",),
        required_approvals=("release-approval",),
        attested_runtime_identity_hash="identity-hash",
        issued_at="2026-07-28T20:00:00Z",
        expires_at="2026-07-29T20:00:00Z",
        limitations=("finite model only",),
    )


def context() -> EnvelopeBindingContext:
    return EnvelopeBindingContext(
        transaction_plan_hash="plan-hash",
        model_hash="model-hash",
        property_hashes=("property-a", "property-b"),
        participant_contract_hashes=("participant-a", "participant-b"),
        authority_hash="authority-hash",
        policy_hash="policy-hash",
        attested_runtime_identity_hash="identity-hash",
    )


def test_envelope_signature_gate_and_invalidation() -> None:
    provider = FixtureProvider()
    envelope = build_operational_envelope(request(), provider)
    verified = verify_operational_envelope(
        envelope,
        provider,
        now="2026-07-28T21:00:00Z",
    )
    assert verified.valid is True
    gate = evaluate_verification_gate(
        envelope,
        provider,
        context(),
        now="2026-07-28T21:00:00Z",
        active_runtime_guards=("fencing-token",),
        approval_refs=("release-approval",),
    )
    assert gate.decision == GateDecision.VERIFIED_WITH_RUNTIME_GUARDS
    changed = context().model_copy(update={"policy_hash": "changed"})
    assert envelope_invalidation_reasons(envelope, changed) == (
        "TWIN_ENVELOPE_POLICY_CHANGED",
    )
    stale_gate = evaluate_verification_gate(
        envelope,
        provider,
        changed,
        now="2026-07-28T21:00:00Z",
    )
    assert stale_gate.decision == GateDecision.ENVELOPE_STALE


def test_gate_requires_approval_and_blocks_missing_guard() -> None:
    provider = FixtureProvider()
    envelope = build_operational_envelope(request(), provider)
    approval = evaluate_verification_gate(
        envelope,
        provider,
        context(),
        now="2026-07-28T21:00:00Z",
    )
    assert approval.decision == GateDecision.HUMAN_APPROVAL_REQUIRED
    guard = evaluate_verification_gate(
        envelope,
        provider,
        context(),
        now="2026-07-28T21:00:00Z",
        approval_refs=("release-approval",),
    )
    assert guard.decision == GateDecision.BLOCKED


def test_existing_permit_and_receipt_accept_optional_envelope_binding() -> None:
    provider = FixtureProvider()
    claims = PermitClaims(
        iss="issuer",
        sub="subject",
        aud="audience",
        jti="permit-1",
        iat="2026-07-28T20:00:00Z",
        nbf="2026-07-28T20:00:00Z",
        exp="2026-07-29T20:00:00Z",
        passport_hash="passport",
        policy_hash="policy",
        action_profile="release",
        resource_hash="resource",
        scope=("execute",),
        operational_envelope_hash="envelope-hash",
    )
    permit = issue_permit(claims, provider)
    result = verify_permit(
        permit,
        provider,
        audience="audience",
        issuer="issuer",
        action_profile="release",
        resource_hash="resource",
        operational_envelope_hash="envelope-hash",
        now="2026-07-28T21:00:00Z",
    )
    assert result.ok is True
    mismatch = verify_permit(
        permit,
        provider,
        audience="audience",
        issuer="issuer",
        action_profile="release",
        resource_hash="resource",
        operational_envelope_hash="other-envelope",
        now="2026-07-28T21:00:00Z",
    )
    assert mismatch.ok is False
    spec = ReceiptSpec(
        receipt_id="receipt-1",
        admission_request_hash="request",
        subject_agent_hash="agent",
        passport_hash="passport",
        evidence_manifest_hash="evidence",
        policy_hash="policy",
        action_category="release",
        resource_category_hash="resource",
        decision="admit",
        reason_codes=("VERIFIED",),
        relying_party_issuer="issuer",
        operational_envelope_ref="envelope-hash",
    )
    assert receipt_payload(spec)["operational_envelope_ref"] == "envelope-hash"
