from __future__ import annotations

from codetrials.attestation.identity import AttestedWorkloadIdentity
from codetrials.attestation.receipts import ExecutionReceiptInput
from codetrials.exchange.permits_v2 import PermitClaims, issue_permit, verify_permit
from codetrials.exchange.receipts_v2 import ReceiptSpec, build_receipt, verify_receipt
from codetrials.exchange.signing import FixtureProvider
from codetrials.memory_integrity.influence import (
    FrozenPlanMemoryBinding,
    bind_memory_service_identity,
    build_influence_receipt,
    build_influence_record,
    build_plan_memory_binding,
    build_twin_memory_binding,
    memory_twin_properties,
    validate_plan_context,
    verify_influence_receipt,
)

HASH_A = "sha256:" + "a" * 64
HASH_B = "sha256:" + "b" * 64
HASH_C = "sha256:" + "c" * 64


def _binding() -> FrozenPlanMemoryBinding:
    return build_plan_memory_binding(
        transaction_plan_hash=HASH_A,
        context_pack_hash=HASH_B,
        memory_policy_hash=HASH_C,
        memory_assumption_hashes=(HASH_A,),
        approval_hash=HASH_C,
        bound_at="2026-08-01T16:00:00Z",
    )


def test_plan_context_binding_invalidates_approval_after_material_change() -> None:
    valid = validate_plan_context(
        _binding(),
        observed_context_pack_hash=HASH_B,
        observed_memory_policy_hash=HASH_C,
    )
    assert valid.valid
    changed = validate_plan_context(
        _binding(),
        observed_context_pack_hash=HASH_A,
        observed_memory_policy_hash=HASH_C,
    )
    assert changed.approval_invalidated
    assert changed.reason_codes == ("MEMORY_CONTEXT_CHANGED",)


def test_all_five_memory_twin_properties_are_critical_and_review_required() -> None:
    properties = memory_twin_properties()
    assert len(properties) == 5
    assert all(item.severity == "critical" and item.generated for item in properties)
    assert {item.applies_to for item in properties} == {
        "state",
        "transition",
        "path",
        "information_flow",
    }
    twin_binding = build_twin_memory_binding(
        operational_envelope_hash=HASH_A,
        context_pack_hash=HASH_B,
        memory_policy_hash=HASH_C,
        memory_assumption_hashes=(HASH_C, HASH_A),
    )
    assert len(twin_binding.property_ids) == 5


def test_action_permit_binds_context_pack_and_memory_policy() -> None:
    provider = FixtureProvider()
    claims = PermitClaims(
        iss="issuer",
        sub="agent",
        aud="enforcer",
        jti="permit-memory",
        iat="2026-08-01T16:00:00Z",
        nbf="2026-08-01T16:00:00Z",
        exp="2026-08-01T16:10:00Z",
        passport_hash=HASH_A,
        policy_hash=HASH_A,
        action_profile="write",
        resource_hash=HASH_A,
        scope=("repository",),
        context_pack_hash=HASH_B,
        memory_policy_hash=HASH_C,
    )
    permit = issue_permit(claims, provider)
    result = verify_permit(
        permit,
        provider,
        audience="enforcer",
        issuer="issuer",
        action_profile="write",
        resource_hash=HASH_A,
        context_pack_hash=HASH_B,
        memory_policy_hash=HASH_C,
        now="2026-08-01T16:05:00Z",
    )
    assert result.ok
    mismatch = verify_permit(
        permit,
        provider,
        audience="enforcer",
        issuer="issuer",
        action_profile="write",
        resource_hash=HASH_A,
        context_pack_hash=HASH_A,
        now="2026-08-01T16:05:00Z",
    )
    assert not mismatch.ok


def test_decision_receipt_and_signed_influence_receipt_bind_memory_chain() -> None:
    provider = FixtureProvider()
    influence = build_influence_record(
        context_pack_hash=HASH_B,
        agent_identity_hash=HASH_A,
        model_or_runtime_hash=HASH_A,
        task_hash=HASH_A,
        transaction_plan_hash=HASH_A,
        operational_envelope_hash=HASH_C,
        action_hash=HASH_B,
        included_memory_hashes=(HASH_C, HASH_A),
        result_category="allowed",
        observed_at="2026-08-01T16:06:00Z",
    )
    influence_receipt = build_influence_receipt(
        influence, issued_at="2026-08-01T16:07:00Z", provider=provider
    )
    assert verify_influence_receipt(influence_receipt, provider)
    decision = build_receipt(
        ReceiptSpec(
            receipt_id="decision-memory",
            admission_request_hash=HASH_A,
            subject_agent_hash=HASH_A,
            passport_hash=HASH_A,
            evidence_manifest_hash=HASH_A,
            policy_hash=HASH_A,
            action_category="write",
            resource_category_hash=HASH_A,
            decision="allow",
            reason_codes=("allowed",),
            relying_party_issuer="issuer",
            context_pack_hash=HASH_B,
            memory_policy_hash=HASH_C,
            memory_influence_ref=influence_receipt.receipt_id,
        ),
        provider,
    )
    verified = verify_receipt(decision, provider)
    assert verified.ok
    evidence = verified.payload["memory_evidence"]
    assert isinstance(evidence, dict)
    assert evidence["context_pack_hash"] == HASH_B


def test_tampered_influence_receipt_fails() -> None:
    record = build_influence_record(
        context_pack_hash=HASH_B,
        agent_identity_hash=HASH_A,
        model_or_runtime_hash=HASH_A,
        task_hash=HASH_A,
        transaction_plan_hash=HASH_A,
        operational_envelope_hash=HASH_C,
        action_hash=HASH_B,
        included_memory_hashes=(HASH_C,),
        result_category="blocked",
        observed_at="2026-08-01T16:08:00Z",
    )
    receipt = build_influence_receipt(record, issued_at="2026-08-01T16:09:00Z")
    assert not verify_influence_receipt(
        receipt.model_copy(update={"signature": "fixture:bad"})
    )


def test_attested_memory_service_identity_and_execution_input_bindings() -> None:
    identity = AttestedWorkloadIdentity.model_validate({
        "identity_id": "identity-memory",
        "deployment_id_hash": HASH_A,
        "agent_identity_hash": HASH_A,
        "runtime_id": "runtime-memory",
        "runtime_manifest_hash": HASH_A,
        "attestation_result_hash": HASH_B,
        "passport_hash": HASH_A,
        "agent_card_hash": HASH_A,
        "authority_hash": HASH_A,
        "workload_public_key_hex": "ab" * 32,
        "workload_public_key_hash": HASH_C,
        "valid_from": "2026-08-01T16:00:00Z",
        "valid_until": "2026-08-01T17:00:00Z",
        "audience": ["memory-integrity"],
        "signer": {"algorithm": "fixture"},
        "signature": "fixture:signed",
    })
    binding = bind_memory_service_identity(
        identity,
        memory_service_identity_hash=HASH_C,
        context_pack_hash=HASH_B,
        configured=True,
    )
    assert binding.status == "verified"
    value = ExecutionReceiptInput(
        execution_type="tool_call",
        action_category="write",
        resource_hash=HASH_A,
        input_hash=HASH_A,
        output_hash=HASH_B,
        tool_or_model_identity_hash=HASH_C,
        started_at="2026-08-01T16:10:00Z",
        ended_at="2026-08-01T16:10:01Z",
        result_category="succeeded",
        execution_nonce_hash=HASH_A,
        policy_hashes=[HASH_C],
        context_pack_hash=HASH_B,
        memory_influence_ref="memory-influence-receipt-fixture",
    )
    assert value.context_pack_hash == HASH_B
