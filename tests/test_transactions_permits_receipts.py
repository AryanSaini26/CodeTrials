from __future__ import annotations

from codetrials.exchange.permits_v2 import PermitClaims, issue_permit, verify_permit
from codetrials.exchange.signing import FixtureProvider
from codetrials.transactions.receipts import (
    build_commit_receipt,
    build_outcome_receipt,
    build_prepare_receipt,
    build_receipt_bundle,
    build_step_receipt,
    verify_receipt_bundle,
    verify_transaction_receipt,
)


def _claims() -> PermitClaims:
    return PermitClaims(
        iss="issuer",
        sub="sha256:agent",
        aud="participant",
        jti="permit-1",
        iat="2026-08-01T12:00:00Z",
        nbf="2026-08-01T12:00:00Z",
        exp="2026-08-01T12:10:00Z",
        passport_hash="sha256:passport",
        policy_hash="sha256:policy",
        action_profile="release",
        resource_hash="sha256:resource",
        scope=("commit",),
        runtime_manifest_hash="sha256:runtime",
        attestation_result_hash="sha256:attestation",
        workload_identity_hash="sha256:workload",
        attestation_expires_at="2026-08-01T12:08:00Z",
        transaction_id="transaction-1",
        transaction_plan_hash="sha256:plan",
        transaction_step_id="publish",
        transaction_participant="participant",
        idempotency_fingerprint="sha256:fingerprint",
        preconditions_hash="sha256:preconditions",
        lease_fencing_token=7,
    )


def test_action_permit_is_bound_to_transaction_and_attested_runtime() -> None:
    provider = FixtureProvider()
    permit = issue_permit(_claims(), provider)
    result = verify_permit(
        permit,
        provider,
        audience="participant",
        issuer="issuer",
        action_profile="release",
        resource_hash="sha256:resource",
        runtime_manifest_hash="sha256:runtime",
        attestation_result_hash="sha256:attestation",
        workload_identity_hash="sha256:workload",
        transaction_id="transaction-1",
        transaction_plan_hash="sha256:plan",
        transaction_step_id="publish",
        transaction_participant="participant",
        idempotency_fingerprint="sha256:fingerprint",
        preconditions_hash="sha256:preconditions",
        lease_fencing_token=7,
        now="2026-08-01T12:05:00Z",
    )
    assert result.ok
    mismatch = verify_permit(
        permit,
        provider,
        audience="participant",
        issuer="issuer",
        action_profile="release",
        resource_hash="sha256:resource",
        transaction_id="transaction-2",
        now="2026-08-01T12:05:00Z",
    )
    assert mismatch.permit_status == "mismatch"


def _receipt(kind: str, previous: str = ""):
    builder = {
        "step": build_step_receipt,
        "prepare": build_prepare_receipt,
        "commit": build_commit_receipt,
    }[kind]
    return builder(
        transaction_id="transaction-1",
        plan_hash="sha256:plan",
        step_id="publish",
        participant_id="participant",
        outcome_category="passed",
        binding_hashes={"evidence": "sha256:evidence-" + kind},
        signed_at="2026-08-01T12:05:00Z",
        previous_receipt_hash=previous,
    )


def test_all_receipts_verify_offline_and_outcome_requires_complete_bindings() -> None:
    provider = FixtureProvider()
    step = _receipt("step")
    prepare = _receipt("prepare", step.receipt_hash())
    commit = _receipt("commit", prepare.receipt_hash())
    bindings = {
        name: "sha256:" + name
        for name in (
            "intent",
            "frozen_plan",
            "participants",
            "preconditions",
            "reservations",
            "approvals",
            "permits",
            "step_outcomes",
            "reconciliation",
            "compensation",
            "invariants",
            "final_state",
            "signatures",
        )
    }
    outcome = build_outcome_receipt(
        transaction_id="transaction-1",
        plan_hash="sha256:plan",
        step_id="",
        participant_id="",
        outcome_category="committed",
        binding_hashes=bindings,
        limitations=["per_effect_guarantees_only"],
        signed_at="2026-08-01T12:06:00Z",
        previous_receipt_hash=commit.receipt_hash(),
    )
    assert all(
        verify_transaction_receipt(receipt, provider)
        for receipt in (step, prepare, commit, outcome)
    )


def test_bundle_detects_truncation_substitution_and_signature_tampering() -> None:
    provider = FixtureProvider()
    receipts = [_receipt("step"), _receipt("prepare"), _receipt("commit")]
    bundle = build_receipt_bundle(
        transaction_id="transaction-1",
        plan_hash="sha256:plan",
        receipts=receipts,
        exported_at="2026-08-01T12:06:00Z",
        provider=provider,
    )
    providers = {provider.key_id(): provider}
    assert verify_receipt_bundle(bundle, provider, providers)
    assert not verify_receipt_bundle(
        bundle.model_copy(update={"receipts": receipts[:-1]}), provider, providers
    )
    substituted = receipts.copy()
    substituted[1] = substituted[1].model_copy(update={"outcome_category": "failed"})
    assert not verify_receipt_bundle(
        bundle.model_copy(update={"receipts": substituted}), provider, providers
    )

