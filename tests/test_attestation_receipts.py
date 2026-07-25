from __future__ import annotations

import pytest

from codetrials.attestation.appraisal import RuntimeAttestationResult
from codetrials.attestation.identity import AttestedWorkloadIdentity
from codetrials.attestation.manifests import RuntimeManifestInput, build_runtime_manifest
from codetrials.attestation.manifests.runtime import ModelIdentity, ToolBundleIdentity
from codetrials.attestation.receipts import (
    ExecutionReceiptInput,
    export_attested_inference_projection,
    export_signed_tool_call_projection,
    generate_execution_receipt,
    import_experimental_projection,
    verify_execution_receipt,
)
from codetrials.exchange.permits_v2 import PermitClaims, issue_permit
from codetrials.exchange.replay import ReplayLedger
from codetrials.exchange.signing import FixtureProvider


def _manifest():  # type: ignore[no-untyped-def]
    return build_runtime_manifest(
        RuntimeManifestInput(
            agent_identity_hash="sha256:" + "1" * 64,
            artifact_digest="sha256:" + "2" * 64,
            model=ModelIdentity(
                provider_category="fixture",
                family_category="coding",
                artifact_digest="sha256:" + "3" * 64,
                runtime_engine_digest="sha256:" + "4" * 64,
            ),
            tools=ToolBundleIdentity(
                descriptor_hashes=["sha256:" + "5" * 64],
                allowed_categories=["source_control"],
                permission_profile="least_privilege",
            ),
            configuration={},
            policy={},
            dependency_manifest_digest="sha256:" + "6" * 64,
            passport_hash="sha256:" + "7" * 64,
            agent_card_hash="sha256:" + "8" * 64,
            authority_hash="sha256:" + "9" * 64,
            expected_platform="fixture",
            expected_tee="fixture",
            minimum_tcb="current",
            valid_from="2026-01-01T00:00:00Z",
            valid_until="2026-01-01T01:00:00Z",
        )
    )


def _result() -> RuntimeAttestationResult:
    signer = FixtureProvider()
    unsigned = RuntimeAttestationResult(
        result_id="result",
        evidence_hash="sha256:" + "a" * 64,
        policy_hash="sha256:" + "b" * 64,
        reference_set_hash="sha256:" + "c" * 64,
        status="verified",
        verified_claims=[],
        failed_claims=[],
        missing_evidence=[],
        trusted_endorsements=[],
        reference_values=[],
        limitations=[],
        required_next_action="issue_attested_workload_identity",
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(
        update={"signature": signer.sign(unsigned.signed_payload())}
    )


def _identity() -> AttestedWorkloadIdentity:
    signer = FixtureProvider()
    unsigned = AttestedWorkloadIdentity(
        identity_id="identity",
        deployment_id_hash="sha256:" + "d" * 64,
        agent_identity_hash="sha256:" + "1" * 64,
        runtime_id="runtime",
        runtime_manifest_hash="sha256:" + "e" * 64,
        attestation_result_hash="sha256:" + "f" * 64,
        passport_hash="sha256:" + "7" * 64,
        agent_card_hash="sha256:" + "8" * 64,
        authority_hash="sha256:" + "9" * 64,
        workload_public_key_hex="ab" * 32,
        workload_public_key_hash="sha256:" + "a" * 64,
        valid_from="2026-01-01T00:00:00Z",
        valid_until="2026-01-01T01:00:00Z",
        audience=["tool-gateway"],
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(
        update={"signature": signer.sign(unsigned.signed_payload())}
    )


def _permit(jti: str) -> dict[str, object]:
    return issue_permit(
        PermitClaims(
            iss="issuer",
            sub="agent",
            aud="tool-gateway",
            jti=jti,
            iat="2026-01-01T00:00:00Z",
            nbf="2026-01-01T00:00:00Z",
            exp="2026-01-01T00:05:00Z",
            passport_hash="sha256:" + "7" * 64,
            policy_hash="sha256:" + "b" * 64,
            action_profile="mutation",
            resource_hash="sha256:" + "1" * 64,
            scope=("write",),
        ),
        FixtureProvider(),
    )


def _input(execution_type: str = "tool_call") -> ExecutionReceiptInput:
    return ExecutionReceiptInput.model_validate(
        {
            "execution_type": execution_type,
            "action_category": "mutation",
            "resource_hash": "sha256:" + "1" * 64,
            "input_hash": "sha256:" + "2" * 64,
            "output_hash": "sha256:" + "3" * 64,
            "tool_or_model_identity_hash": "sha256:" + "4" * 64,
            "started_at": "2026-01-01T00:00:01Z",
            "ended_at": "2026-01-01T00:00:02Z",
            "result_category": "succeeded",
            "execution_nonce_hash": "sha256:" + "5" * 64,
            "policy_hashes": ["sha256:" + "b" * 64],
        }
    )


@pytest.mark.parametrize(
    "execution_type",
    ["tool_call", "model_inference", "agent_delegation"],
)
def test_receipt_types_are_signed_and_offline_verifiable(execution_type: str) -> None:
    receipt = generate_execution_receipt(
        _input(execution_type),
        _identity(),
        _manifest(),
        _result(),
        _permit(execution_type),
        replay_ledger=ReplayLedger(),
        provider=FixtureProvider(),
    )
    assert verify_execution_receipt(receipt, FixtureProvider()).valid


def test_permit_replay_is_rejected() -> None:
    ledger = ReplayLedger()
    permit = _permit("single-use")
    generate_execution_receipt(
        _input(), _identity(), _manifest(), _result(), permit, replay_ledger=ledger
    )
    with pytest.raises(ValueError, match="replay"):
        generate_execution_receipt(
            _input(), _identity(), _manifest(), _result(), permit, replay_ledger=ledger
        )


def test_receipt_chain_and_substitution_checks_fail_closed() -> None:
    first = generate_execution_receipt(
        _input(),
        _identity(),
        _manifest(),
        _result(),
        _permit("first"),
        replay_ledger=ReplayLedger(),
    )
    second = generate_execution_receipt(
        _input("model_inference"),
        _identity(),
        _manifest(),
        _result(),
        _permit("second"),
        replay_ledger=ReplayLedger(),
        previous=first,
    )
    assert verify_execution_receipt(second, FixtureProvider(), previous=first).valid
    substituted = verify_execution_receipt(
        second,
        FixtureProvider(),
        expected_resource_hash="sha256:" + "f" * 64,
        previous=first,
    )
    assert not substituted.valid
    assert "execution_receipt_resource_substitution" in substituted.reasons


def test_experimental_projections_are_hash_only_and_round_trip() -> None:
    receipt = generate_execution_receipt(
        _input(),
        _identity(),
        _manifest(),
        _result(),
        _permit("projection"),
        replay_ledger=ReplayLedger(),
    )
    inference = export_attested_inference_projection(receipt)
    tool = export_signed_tool_call_projection(receipt)
    assert inference["experimental"] is True
    assert tool["status"] == "work_in_progress_not_a_core_dependency"
    assert import_experimental_projection(tool)["native_receipt_hash"]
