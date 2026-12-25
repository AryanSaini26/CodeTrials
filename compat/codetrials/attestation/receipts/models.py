"""Attested Execution Receipt v1 generation and offline verification."""

from __future__ import annotations

from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field

from codetrials.attestation.appraisal import RuntimeAttestationResult
from codetrials.attestation.identity import AttestedWorkloadIdentity
from codetrials.attestation.manifests import RuntimeReferenceManifest
from codetrials.exchange.common import hash_obj, make_id
from codetrials.exchange.permits_v2 import permit_id
from codetrials.exchange.replay import ReplayLedger
from codetrials.exchange.signing import FixtureProvider, SigningProvider

ExecutionType = Literal["tool_call", "model_inference", "agent_delegation"]


class ExecutionReceiptInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    execution_type: ExecutionType
    action_category: str
    resource_hash: str
    input_hash: str
    output_hash: str
    tool_or_model_identity_hash: str
    started_at: str
    ended_at: str
    result_category: str
    execution_nonce_hash: str
    policy_hashes: list[str]
    context_pack_hash: str = ""
    memory_influence_ref: str = ""
    limitations: list[str] = Field(default_factory=lambda: [])


class AttestedExecutionReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["4.8"] = "4.8"
    receipt_version: Literal["1"] = "1"
    receipt_id: str
    execution_type: ExecutionType
    subject_agent_hash: str
    workload_identity_hash: str
    runtime_manifest_hash: str
    attestation_result_hash: str
    passport_hash: str
    action_permit_hash: str
    action_permit_id_hash: str
    action_category: str
    resource_hash: str
    input_hash: str
    output_hash: str
    tool_or_model_identity_hash: str
    started_at: str
    ended_at: str
    result_category: str
    execution_nonce_hash: str
    policy_hashes: list[str]
    context_pack_hash: str = ""
    memory_influence_ref: str = ""
    limitations: list[str]
    sequence: int = Field(ge=1)
    previous_receipt_hash: str | None = None
    signer: dict[str, object]
    signature: str
    privacy: str = "source-free execution evidence; content and private identity excluded"

    def signed_payload(self) -> dict[str, object]:
        payload = self.model_dump(mode="json", exclude={"signer", "signature"})
        if not self.context_pack_hash:
            payload.pop("context_pack_hash", None)
        if not self.memory_influence_ref:
            payload.pop("memory_influence_ref", None)
        return payload


class ReceiptVerification(BaseModel):
    model_config = ConfigDict(extra="forbid")
    valid: bool
    reasons: list[str]
    receipt_hash: str
    chain_valid: bool


def generate_execution_receipt(
    value: ExecutionReceiptInput,
    identity: AttestedWorkloadIdentity,
    manifest: RuntimeReferenceManifest,
    result: RuntimeAttestationResult,
    action_permit: dict[str, object],
    *,
    replay_ledger: ReplayLedger,
    provider: SigningProvider | None = None,
    previous: AttestedExecutionReceipt | None = None,
) -> AttestedExecutionReceipt:
    permit_jti = permit_id(action_permit)
    if not permit_jti:
        raise ValueError("execution receipt requires a typed Action Permit")
    if not replay_ledger.consume(permit_jti, max_use=1):
        raise ValueError("Action Permit replay detected")
    signer = provider or FixtureProvider()
    previous_hash = (
        hash_obj(previous.model_dump(mode="json")) if previous is not None else None
    )
    sequence = previous.sequence + 1 if previous is not None else 1
    permit_hash = hash_obj(action_permit)
    unsigned = AttestedExecutionReceipt(
        receipt_id=make_id(
            "execution-receipt",
            [
                identity.identity_id,
                permit_hash,
                value.execution_nonce_hash,
                sequence,
                previous_hash,
            ],
        ),
        execution_type=value.execution_type,
        subject_agent_hash=identity.agent_identity_hash,
        workload_identity_hash=hash_obj(identity.model_dump(mode="json")),
        runtime_manifest_hash=hash_obj(manifest.model_dump(mode="json")),
        attestation_result_hash=hash_obj(result.model_dump(mode="json")),
        passport_hash=identity.passport_hash,
        action_permit_hash=permit_hash,
        action_permit_id_hash=hash_obj({"permit_id": permit_jti}),
        action_category=value.action_category,
        resource_hash=value.resource_hash,
        input_hash=value.input_hash,
        output_hash=value.output_hash,
        tool_or_model_identity_hash=value.tool_or_model_identity_hash,
        started_at=value.started_at,
        ended_at=value.ended_at,
        result_category=value.result_category,
        execution_nonce_hash=value.execution_nonce_hash,
        policy_hashes=sorted(set(value.policy_hashes)),
        context_pack_hash=value.context_pack_hash,
        memory_influence_ref=value.memory_influence_ref,
        limitations=sorted(set(value.limitations)),
        sequence=sequence,
        previous_receipt_hash=previous_hash,
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(
        update={"signature": signer.sign(unsigned.signed_payload())}
    )


def verify_execution_receipt(
    receipt: AttestedExecutionReceipt,
    provider: SigningProvider,
    *,
    expected_resource_hash: str | None = None,
    expected_input_hash: str | None = None,
    expected_output_hash: str | None = None,
    expected_identity_hash: str | None = None,
    expected_permit_hash: str | None = None,
    previous: AttestedExecutionReceipt | None = None,
) -> ReceiptVerification:
    reasons: list[str] = []
    if not provider.verify(receipt.signed_payload(), receipt.signature):
        reasons.append("execution_receipt_signature_invalid")
    bindings = {
        "resource": (expected_resource_hash, receipt.resource_hash),
        "input": (expected_input_hash, receipt.input_hash),
        "output": (expected_output_hash, receipt.output_hash),
        "identity": (expected_identity_hash, receipt.workload_identity_hash),
        "permit": (expected_permit_hash, receipt.action_permit_hash),
    }
    for name, (expected, observed) in bindings.items():
        if expected is not None and expected != observed:
            reasons.append(f"execution_receipt_{name}_substitution")
    chain_valid = True
    if previous is None:
        if receipt.sequence != 1 or receipt.previous_receipt_hash is not None:
            chain_valid = False
    else:
        expected_previous = hash_obj(previous.model_dump(mode="json"))
        if (
            receipt.sequence != previous.sequence + 1
            or receipt.previous_receipt_hash != expected_previous
        ):
            chain_valid = False
    if not chain_valid:
        reasons.append("execution_receipt_chain_invalid")
    return ReceiptVerification(
        valid=not reasons,
        reasons=reasons,
        receipt_hash=hash_obj(receipt.model_dump(mode="json")),
        chain_valid=chain_valid,
    )


def export_attested_inference_projection(
    receipt: AttestedExecutionReceipt,
) -> dict[str, object]:
    return _experimental_projection("attested-inference-receipt-wip", receipt)


def export_signed_tool_call_projection(
    receipt: AttestedExecutionReceipt,
) -> dict[str, object]:
    return _experimental_projection("signed-tool-call-receipt-wip", receipt)


def import_experimental_projection(payload: object) -> dict[str, str]:
    if not isinstance(payload, dict):
        return {}
    value = cast("dict[str, object]", payload)
    if value.get("experimental") is not True:
        return {}
    return {
        "format": str(value.get("format", "")),
        "native_receipt_hash": str(value.get("native_receipt_hash", "")),
    }


def _experimental_projection(
    format_name: str,
    receipt: AttestedExecutionReceipt,
) -> dict[str, object]:
    return {
        "experimental": True,
        "format": format_name,
        "status": "work_in_progress_not_a_core_dependency",
        "native_receipt_hash": hash_obj(receipt.model_dump(mode="json")),
        "execution_type": receipt.execution_type,
        "result_category": receipt.result_category,
    }
