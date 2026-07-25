"""Composite attestation models and deterministic weakest-link evaluation."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from codetrials.attestation.providers import AttestationEvidence
from codetrials.exchange.common import hash_obj, make_id
from codetrials.exchange.signing import FixtureProvider, SigningProvider

ComponentType = Literal[
    "host",
    "vm",
    "tee",
    "container",
    "workload",
    "cpu",
    "gpu",
    "model",
    "tools",
    "configuration",
    "policy",
    "workload_key",
]
OutcomeStatus = Literal["trusted", "limited", "denied"]


class ComponentEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")
    component_id: str
    component_type: ComponentType
    parent_component_id: str | None = None
    evidence: AttestationEvidence


class CompositeRuntimeEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["4.8"] = "4.8"
    composite_id: str
    nonce: str
    workload_key_hash: str | None = None
    components: list[ComponentEvidence]
    relationships_valid: bool
    relationship_errors: list[str]
    privacy: str = "normalized component claims and hashes only"


class CompositeCompletenessPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")
    required_components: list[ComponentType]
    conditional_components: dict[str, list[ComponentType]] = Field(
        default_factory=dict
    )
    maximum_age_seconds: int = Field(default=300, ge=1)
    require_current_tcb: bool = True
    deny_debug: bool = True
    require_hardware_for: list[ComponentType] = Field(
        default_factory=lambda: [],
    )


class ComponentOutcome(BaseModel):
    model_config = ConfigDict(extra="forbid")
    component_type: ComponentType
    status: OutcomeStatus
    reasons: list[str]
    evidence_hash: str | None = None


class CompositeAttestationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["4.8"] = "4.8"
    result_id: str
    composite_evidence_hash: str
    policy_hash: str
    status: OutcomeStatus
    required_components: list[ComponentType]
    component_outcomes: list[ComponentOutcome]
    limitations: list[str]
    next_action: str
    signer: dict[str, object]
    signature: str
    privacy: str = "source-free composite appraisal"

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


def build_composite_evidence(
    nonce: str,
    components: list[ComponentEvidence],
    *,
    workload_key_hash: str | None = None,
) -> CompositeRuntimeEvidence:
    errors = _relationship_errors(components)
    projection = [
        {
            "component_id": item.component_id,
            "component_type": item.component_type,
            "parent": item.parent_component_id,
            "evidence_hash": hash_obj(item.evidence.model_dump(mode="json")),
        }
        for item in components
    ]
    return CompositeRuntimeEvidence(
        composite_id=make_id("composite", [nonce, workload_key_hash, projection]),
        nonce=nonce,
        workload_key_hash=workload_key_hash,
        components=components,
        relationships_valid=not errors,
        relationship_errors=errors,
    )


def evaluate_composite(
    evidence: CompositeRuntimeEvidence,
    policy: CompositeCompletenessPolicy,
    *,
    context: str | None = None,
    provider: SigningProvider | None = None,
) -> CompositeAttestationResult:
    signer = provider or FixtureProvider()
    required = set(policy.required_components)
    if context is not None:
        required.update(policy.conditional_components.get(context, []))
    by_type = {item.component_type: item for item in evidence.components}
    outcomes = [
        _evaluate_component(component_type, by_type.get(component_type), evidence, policy)
        for component_type in sorted(required)
    ]
    if not evidence.relationships_valid:
        outcomes.append(
            ComponentOutcome(
                component_type="workload",
                status="denied",
                reasons=evidence.relationship_errors,
            )
        )
    status: OutcomeStatus = _weakest(outcomes)
    limitations = sorted(
        {
            limitation
            for item in evidence.components
            for limitation in item.evidence.limitations
        }
    )
    unsigned = CompositeAttestationResult(
        result_id=make_id(
            "composite-result",
            [evidence.composite_id, policy.model_dump(mode="json"), context],
        ),
        composite_evidence_hash=hash_obj(evidence.model_dump(mode="json")),
        policy_hash=hash_obj(policy.model_dump(mode="json")),
        status=status,
        required_components=sorted(required),
        component_outcomes=outcomes,
        limitations=limitations,
        next_action={
            "trusted": "issue_attested_workload_identity",
            "limited": "review_limitations",
            "denied": "deny_and_collect_fresh_complete_evidence",
        }[status],
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_composite_result(
    result: CompositeAttestationResult,
    provider: SigningProvider,
) -> bool:
    return provider.verify(result.signed_payload(), result.signature)


def _evaluate_component(
    component_type: ComponentType,
    item: ComponentEvidence | None,
    composite: CompositeRuntimeEvidence,
    policy: CompositeCompletenessPolicy,
) -> ComponentOutcome:
    if item is None:
        return ComponentOutcome(
            component_type=component_type,
            status="denied",
            reasons=["required_component_missing"],
        )
    value = item.evidence
    reasons: list[str] = []
    if not value.signature_verified:
        reasons.append("signature_invalid")
    if not value.certificate_chain_verified:
        reasons.append("certificate_chain_invalid")
    if value.nonce != composite.nonce:
        reasons.append("nonce_mismatch")
    if value.freshness_seconds > policy.maximum_age_seconds:
        reasons.append("evidence_stale")
    if policy.require_current_tcb and value.tcb_status != "current":
        reasons.append("tcb_not_current")
    if policy.deny_debug and value.debug:
        reasons.append("debug_mode_detected")
    if component_type in policy.require_hardware_for and not value.hardware_backed:
        reasons.append("hardware_attestation_required")
    if (
        component_type == "workload_key"
        and composite.workload_key_hash is not None
        and value.workload_key_hash != composite.workload_key_hash
    ):
        reasons.append("workload_key_mismatch")
    status: OutcomeStatus = "denied" if reasons else (
        "limited" if value.limitations else "trusted"
    )
    return ComponentOutcome(
        component_type=component_type,
        status=status,
        reasons=reasons or list(value.limitations),
        evidence_hash=hash_obj(value.model_dump(mode="json")),
    )


def _weakest(outcomes: list[ComponentOutcome]) -> OutcomeStatus:
    statuses = {item.status for item in outcomes}
    if "denied" in statuses:
        return "denied"
    if "limited" in statuses:
        return "limited"
    return "trusted"


def _relationship_errors(components: list[ComponentEvidence]) -> list[str]:
    identifiers = {item.component_id for item in components}
    errors = [
        f"unknown_parent:{item.component_id}"
        for item in components
        if item.parent_component_id is not None
        and item.parent_component_id not in identifiers
    ]
    parents = {
        item.component_id: item.parent_component_id
        for item in components
        if item.parent_component_id is not None
    }
    for component_id in parents:
        seen: set[str] = set()
        current = component_id
        while current in parents:
            if current in seen:
                errors.append(f"relationship_cycle:{component_id}")
                break
            seen.add(current)
            current = parents[current]
    return sorted(set(errors))
