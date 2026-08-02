"""Action influence chain and fail-closed runtime bindings."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from codetrials.attestation.identity import AttestedWorkloadIdentity
from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.memory_integrity.privacy import assert_public_artifact
from codetrials.memory_integrity.signing import offline_provider
from codetrials.twin.ir.expressions import Expression
from codetrials.twin.properties.schema import PropertyCategory, PropertySpecification


class MemoryInfluenceRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-influence-record.v1"
    artifact_type: str = "memory_influence_record"
    record_id: str
    context_pack_hash: str
    agent_identity_hash: str
    model_or_runtime_hash: str
    task_hash: str
    transaction_plan_hash: str
    operational_envelope_hash: str
    action_hash: str
    included_memory_hashes: tuple[str, ...] = Field(min_length=1)
    result_category: str
    observed_at: str
    limitations: tuple[str, ...] = (
        "records declared memory influence; it does not prove behavioral causality",
    )


class PlanContextValidation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    plan_hash: str
    approved_context_pack_hash: str
    observed_context_pack_hash: str
    approved_memory_policy_hash: str
    observed_memory_policy_hash: str
    valid: bool
    approval_invalidated: bool
    reason_codes: tuple[str, ...]


class FrozenPlanMemoryBinding(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "frozen-plan-memory-binding.v1"
    transaction_plan_hash: str
    context_pack_hash: str
    memory_policy_hash: str
    memory_assumption_hashes: tuple[str, ...]
    approval_hash: str
    bound_at: str


class MemoryTwinAssumptionBinding(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-twin-assumption-binding.v1"
    operational_envelope_hash: str
    context_pack_hash: str
    memory_policy_hash: str
    memory_assumption_hashes: tuple[str, ...]
    property_ids: tuple[str, ...]


class MemoryServiceIdentityBinding(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    binding_id: str
    workload_identity_hash: str
    memory_service_identity_hash: str
    runtime_manifest_hash: str
    attestation_result_hash: str
    context_pack_hash: str
    configured: bool
    status: str


class MemoryInfluenceReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-influence-receipt.v1"
    artifact_type: str = "memory_influence_receipt"
    receipt_id: str
    influence_record_hash: str
    context_pack_hash: str
    transaction_plan_hash: str
    operational_envelope_hash: str
    action_hash: str
    result_category: str
    issued_at: str
    signer: dict[str, object]
    signature: str

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


def build_influence_record(
    *,
    context_pack_hash: str,
    agent_identity_hash: str,
    model_or_runtime_hash: str,
    task_hash: str,
    transaction_plan_hash: str,
    operational_envelope_hash: str,
    action_hash: str,
    included_memory_hashes: tuple[str, ...],
    result_category: str,
    observed_at: str,
) -> MemoryInfluenceRecord:
    bindings = {
        "context_pack_hash": context_pack_hash,
        "agent_identity_hash": agent_identity_hash,
        "model_or_runtime_hash": model_or_runtime_hash,
        "task_hash": task_hash,
        "transaction_plan_hash": transaction_plan_hash,
        "operational_envelope_hash": operational_envelope_hash,
        "action_hash": action_hash,
        "included_memory_hashes": tuple(sorted(set(included_memory_hashes))),
        "result_category": result_category,
        "observed_at": observed_at,
    }
    return MemoryInfluenceRecord(
        record_id="memory-influence-" + hash_obj(bindings)[:24],
        context_pack_hash=context_pack_hash,
        agent_identity_hash=agent_identity_hash,
        model_or_runtime_hash=model_or_runtime_hash,
        task_hash=task_hash,
        transaction_plan_hash=transaction_plan_hash,
        operational_envelope_hash=operational_envelope_hash,
        action_hash=action_hash,
        included_memory_hashes=tuple(sorted(set(included_memory_hashes))),
        result_category=result_category,
        observed_at=observed_at,
    )


def build_plan_memory_binding(
    *,
    transaction_plan_hash: str,
    context_pack_hash: str,
    memory_policy_hash: str,
    memory_assumption_hashes: tuple[str, ...],
    approval_hash: str,
    bound_at: str,
) -> FrozenPlanMemoryBinding:
    return FrozenPlanMemoryBinding(
        transaction_plan_hash=transaction_plan_hash,
        context_pack_hash=context_pack_hash,
        memory_policy_hash=memory_policy_hash,
        memory_assumption_hashes=tuple(sorted(set(memory_assumption_hashes))),
        approval_hash=approval_hash,
        bound_at=bound_at,
    )


def build_twin_memory_binding(
    *,
    operational_envelope_hash: str,
    context_pack_hash: str,
    memory_policy_hash: str,
    memory_assumption_hashes: tuple[str, ...],
) -> MemoryTwinAssumptionBinding:
    return MemoryTwinAssumptionBinding(
        operational_envelope_hash=operational_envelope_hash,
        context_pack_hash=context_pack_hash,
        memory_policy_hash=memory_policy_hash,
        memory_assumption_hashes=tuple(sorted(set(memory_assumption_hashes))),
        property_ids=tuple(item.property_id for item in memory_twin_properties()),
    )


def validate_plan_context(
    binding: FrozenPlanMemoryBinding,
    *,
    observed_context_pack_hash: str,
    observed_memory_policy_hash: str,
) -> PlanContextValidation:
    context_changed = binding.context_pack_hash != observed_context_pack_hash
    policy_changed = binding.memory_policy_hash != observed_memory_policy_hash
    valid = bool(binding.context_pack_hash and binding.memory_policy_hash) and not (
        context_changed or policy_changed
    )
    reasons: list[str] = []
    if not binding.context_pack_hash or not binding.memory_policy_hash:
        reasons.append("MEMORY_CONTEXT_BINDING_MISSING")
    if context_changed:
        reasons.append("MEMORY_CONTEXT_CHANGED")
    if policy_changed:
        reasons.append("MEMORY_POLICY_CHANGED")
    return PlanContextValidation(
        plan_hash=binding.transaction_plan_hash,
        approved_context_pack_hash=binding.context_pack_hash,
        observed_context_pack_hash=observed_context_pack_hash,
        approved_memory_policy_hash=binding.memory_policy_hash,
        observed_memory_policy_hash=observed_memory_policy_hash,
        valid=valid,
        approval_invalidated=not valid,
        reason_codes=tuple(reasons),
    )


def bind_memory_service_identity(
    identity: AttestedWorkloadIdentity,
    *,
    memory_service_identity_hash: str,
    context_pack_hash: str,
    configured: bool,
) -> MemoryServiceIdentityBinding:
    if configured and memory_service_identity_hash != identity.workload_public_key_hash:
        raise ValueError("memory service identity does not match attested workload")
    identity_hash = "sha256:" + hash_obj(identity.model_dump(mode="json"))
    return MemoryServiceIdentityBinding(
        binding_id="memory-service-binding-"
        + hash_obj((identity_hash, memory_service_identity_hash, context_pack_hash))[:24],
        workload_identity_hash=identity_hash,
        memory_service_identity_hash=memory_service_identity_hash,
        runtime_manifest_hash=identity.runtime_manifest_hash,
        attestation_result_hash=identity.attestation_result_hash,
        context_pack_hash=context_pack_hash,
        configured=configured,
        status="verified" if configured else "not_configured",
    )


def memory_twin_properties() -> tuple[PropertySpecification, ...]:
    rows = (
        (
            "untrusted-memory-protected-precondition",
            PropertyCategory.AUTHORIZATION,
            "untrusted_memory_satisfies_protected_precondition",
            "state",
        ),
        (
            "derivation-authority-elevation",
            PropertyCategory.AUTHORIZATION,
            "unapproved_memory_authority_elevation",
            "transition",
        ),
        (
            "revoked-memory-future-action",
            PropertyCategory.SAFETY,
            "revoked_memory_influences_action",
            "path",
        ),
        (
            "cross-tenant-memory-sink",
            PropertyCategory.DATA_FLOW,
            "cross_tenant_memory_reaches_sink",
            "information_flow",
        ),
        (
            "stale-memory-current-state",
            PropertyCategory.INTEGRITY,
            "stale_memory_satisfies_current_state",
            "state",
        ),
    )
    return tuple(
        PropertySpecification.model_validate({
            "property_id": f"property-memory-{name}",
            "category": category,
            "applies_to": applies_to,
            "predicate": Expression(operator="eq", operands=(f"${variable}", False)),
            "severity": "critical",
            "limitations": ("requires reviewed Operational Twin memory-variable binding",),
        })
        for name, category, variable, applies_to in rows
    )


def build_influence_receipt(
    record: MemoryInfluenceRecord,
    *,
    issued_at: str,
    provider: SigningProvider | None = None,
) -> MemoryInfluenceReceipt:
    signer = provider or FixtureProvider()
    record_hash = "sha256:" + hash_obj(record.model_dump(mode="json"))
    unsigned = MemoryInfluenceReceipt(
        receipt_id="memory-influence-receipt-" + hash_obj((record_hash, issued_at))[:24],
        influence_record_hash=record_hash,
        context_pack_hash=record.context_pack_hash,
        transaction_plan_hash=record.transaction_plan_hash,
        operational_envelope_hash=record.operational_envelope_hash,
        action_hash=record.action_hash,
        result_category=record.result_category,
        issued_at=issued_at,
        signer=signer.public_material(),
        signature="pending",
    )
    assert_public_artifact(unsigned.signed_payload(), source="memory-influence-receipt")
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_influence_receipt(
    receipt: MemoryInfluenceReceipt, provider: SigningProvider | None = None
) -> bool:
    verifier = provider or offline_provider(receipt.signer)
    return bool(verifier and verifier.verify(receipt.signed_payload(), receipt.signature))
