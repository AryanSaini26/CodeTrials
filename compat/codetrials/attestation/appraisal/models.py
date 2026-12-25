"""Fail-closed runtime evidence appraisal and relying-party decisions."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from codetrials.attestation.providers import AttestationEvidence
from codetrials.attestation.references import EndorsementBundle, ReferenceValueSet
from codetrials.exchange.common import hash_obj, make_id
from codetrials.exchange.signing import FixtureProvider, SigningProvider


class AppraisalPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["1"] = "1"
    policy_id: str
    accepted_providers: list[str]
    required_evidence: list[str] = Field(default_factory=lambda: [])
    accepted_platforms: list[str]
    required_tee: str | None = None
    reference_value_sets: list[str]
    required_endorsement_categories: list[str] = Field(default_factory=lambda: [])
    debug_policy: Literal["deny", "allow"] = "deny"
    minimum_tcb: Literal["current", "any"] = "current"
    maximum_evidence_age_seconds: int = Field(default=300, ge=1)
    require_provenance: bool = True
    require_workload_identity: bool = False
    required_components: list[str] = Field(default_factory=lambda: [])
    failure_behavior: Literal["deny", "manual_review"] = "deny"


class CompiledAppraisalPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["4.8"] = "4.8"
    policy: AppraisalPolicy
    policy_hash: str
    compiler: Literal["codetrials-attestation-policy-v1"] = (
        "codetrials-attestation-policy-v1"
    )


class PolicyNegotiation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    accepted: bool
    reasons: list[str]
    required_policy_hash: str
    candidate_policy_hash: str
    effective_policy: AppraisalPolicy | None = None


class RuntimeAttestationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["4.8"] = "4.8"
    result_id: str
    evidence_hash: str
    policy_hash: str
    reference_set_hash: str
    status: Literal["verified", "denied", "review_required"]
    verified_claims: list[str]
    failed_claims: list[str]
    missing_evidence: list[str]
    trusted_endorsements: list[str]
    reference_values: list[str]
    limitations: list[str]
    required_next_action: str
    signer: dict[str, object]
    signature: str
    privacy: str = "source-free appraisal result; hashes, categories, and reason codes only"

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


class RelyingPartyAppraisal(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: Literal["admit", "deny", "manual_review"]
    reasons: list[str]
    result_hash: str
    required_next_action: str


def compile_policy(policy: AppraisalPolicy | dict[str, object]) -> CompiledAppraisalPolicy:
    value = (
        policy
        if isinstance(policy, AppraisalPolicy)
        else AppraisalPolicy.model_validate(policy)
    )
    normalized = value.model_copy(
        update={
            "accepted_providers": sorted(set(value.accepted_providers)),
            "required_evidence": sorted(set(value.required_evidence)),
            "accepted_platforms": sorted(set(value.accepted_platforms)),
            "reference_value_sets": sorted(set(value.reference_value_sets)),
            "required_endorsement_categories": sorted(
                set(value.required_endorsement_categories)
            ),
            "required_components": sorted(set(value.required_components)),
        }
    )
    return CompiledAppraisalPolicy(
        policy=normalized,
        policy_hash=hash_obj(normalized.model_dump(mode="json")),
    )


def negotiate_policy(
    required: AppraisalPolicy,
    candidate: AppraisalPolicy,
) -> PolicyNegotiation:
    reasons: list[str] = []
    if not set(candidate.accepted_providers).issubset(required.accepted_providers):
        reasons.append("provider_trust_would_expand")
    if not set(candidate.accepted_platforms).issubset(required.accepted_platforms):
        reasons.append("platform_trust_would_expand")
    if not set(required.required_evidence).issubset(candidate.required_evidence):
        reasons.append("required_evidence_would_be_removed")
    if not set(required.required_components).issubset(candidate.required_components):
        reasons.append("required_component_would_be_removed")
    if required.require_provenance and not candidate.require_provenance:
        reasons.append("provenance_requirement_would_be_removed")
    if required.require_workload_identity and not candidate.require_workload_identity:
        reasons.append("identity_requirement_would_be_removed")
    if required.debug_policy == "deny" and candidate.debug_policy != "deny":
        reasons.append("debug_policy_would_be_weakened")
    if candidate.maximum_evidence_age_seconds > required.maximum_evidence_age_seconds:
        reasons.append("freshness_window_would_expand")
    if required.minimum_tcb == "current" and candidate.minimum_tcb != "current":
        reasons.append("tcb_requirement_would_be_weakened")
    required_compiled = compile_policy(required)
    candidate_compiled = compile_policy(candidate)
    return PolicyNegotiation(
        accepted=not reasons,
        reasons=reasons,
        required_policy_hash=required_compiled.policy_hash,
        candidate_policy_hash=candidate_compiled.policy_hash,
        effective_policy=candidate_compiled.policy if not reasons else None,
    )


def appraise_evidence(
    evidence: AttestationEvidence,
    references: ReferenceValueSet,
    policy: AppraisalPolicy,
    *,
    endorsements: EndorsementBundle | None = None,
    provenance_valid: bool = False,
    workload_identity_present: bool = False,
    component_types: list[str] | None = None,
    provider: SigningProvider | None = None,
) -> RuntimeAttestationResult:
    signer = provider or FixtureProvider()
    compiled = compile_policy(policy)
    verified: list[str] = []
    failed: list[str] = []
    missing: list[str] = []
    _claim(
        evidence.provider in policy.accepted_providers,
        "provider_accepted",
        verified,
        failed,
    )
    _claim(
        evidence.platform_identity_category in policy.accepted_platforms,
        "platform_accepted",
        verified,
        failed,
    )
    _claim(evidence.signature_verified, "signature_verified", verified, failed)
    _claim(
        evidence.certificate_chain_verified,
        "certificate_chain_verified",
        verified,
        failed,
    )
    _claim(
        evidence.freshness_seconds <= policy.maximum_evidence_age_seconds,
        "evidence_fresh",
        verified,
        failed,
    )
    _claim(
        policy.debug_policy == "allow" or not evidence.debug,
        "debug_policy_satisfied",
        verified,
        failed,
    )
    _claim(
        policy.minimum_tcb == "any" or evidence.tcb_status == "current",
        "minimum_tcb_satisfied",
        verified,
        failed,
    )
    if policy.required_tee is not None:
        _claim(
            policy.required_tee in {
                evidence.evidence_type,
                evidence.platform_identity_category,
            },
            "required_tee_satisfied",
            verified,
            failed,
        )
    for evidence_type in policy.required_evidence:
        if evidence.evidence_type != evidence_type:
            missing.append(f"evidence_type:{evidence_type}")
    if references.set_id not in policy.reference_value_sets:
        failed.append("reference_set_not_accepted")
    active_digests = {
        value.digest
        for value in references.values
        if value.lifecycle in {"active", "grace_period", "emergency_replacement"}
    }
    matched_references = sorted(
        value.reference_id
        for value in references.values
        if value.digest in evidence.measurements.values()
    )
    for name, digest in sorted(evidence.measurements.items()):
        _claim(
            digest in active_digests,
            f"measurement:{name}",
            verified,
            failed,
        )
    if not evidence.measurements:
        missing.append("measurements")
    if policy.require_provenance:
        _claim(provenance_valid, "provenance_valid", verified, failed)
    if policy.require_workload_identity:
        _claim(
            workload_identity_present,
            "workload_identity_present",
            verified,
            failed,
        )
    observed_components = set(component_types or [])
    for component in policy.required_components:
        if component not in observed_components:
            missing.append(f"component:{component}")
    trusted_endorsements = _trusted_endorsements(
        endorsements,
        policy.required_endorsement_categories,
        missing,
    )
    status: Literal["verified", "denied", "review_required"]
    if failed or missing:
        status = "denied" if policy.failure_behavior == "deny" else "review_required"
    else:
        status = "verified"
    next_action = {
        "verified": "issue_attested_workload_identity",
        "denied": "deny_runtime_and_collect_corrected_evidence",
        "review_required": "hold_runtime_for_manual_review",
    }[status]
    unsigned = RuntimeAttestationResult(
        result_id=make_id(
            "attestation-result",
            [evidence.raw_evidence_hash, compiled.policy_hash, references.set_id],
        ),
        evidence_hash=hash_obj(evidence.model_dump(mode="json")),
        policy_hash=compiled.policy_hash,
        reference_set_hash=hash_obj(references.model_dump(mode="json")),
        status=status,
        verified_claims=sorted(set(verified)),
        failed_claims=sorted(set(failed)),
        missing_evidence=sorted(set(missing)),
        trusted_endorsements=trusted_endorsements,
        reference_values=matched_references,
        limitations=sorted(set(evidence.limitations)),
        required_next_action=next_action,
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def appraise_for_relying_party(
    result: RuntimeAttestationResult,
    provider: SigningProvider,
) -> RelyingPartyAppraisal:
    signature_valid = provider.verify(result.signed_payload(), result.signature)
    if not signature_valid:
        return RelyingPartyAppraisal(
            decision="deny",
            reasons=["runtime_attestation_signature_invalid"],
            result_hash=hash_obj(result.model_dump(mode="json")),
            required_next_action="obtain_a_valid_signed_attestation_result",
        )
    if result.status == "verified":
        decision: Literal["admit", "deny", "manual_review"] = "admit"
    elif result.status == "review_required":
        decision = "manual_review"
    else:
        decision = "deny"
    return RelyingPartyAppraisal(
        decision=decision,
        reasons=result.failed_claims + result.missing_evidence,
        result_hash=hash_obj(result.model_dump(mode="json")),
        required_next_action=result.required_next_action,
    )


def verify_runtime_attestation_result(
    result: RuntimeAttestationResult,
    provider: SigningProvider,
) -> bool:
    return provider.verify(result.signed_payload(), result.signature)


def explain_result(result: RuntimeAttestationResult) -> dict[str, object]:
    return {
        "status": result.status,
        "verified_claims": result.verified_claims,
        "failed_claims": result.failed_claims,
        "missing_evidence": result.missing_evidence,
        "trusted_endorsements": result.trusted_endorsements,
        "reference_values": result.reference_values,
        "limitations": result.limitations,
        "required_next_action": result.required_next_action,
    }


def _claim(
    condition: bool,
    name: str,
    verified: list[str],
    failed: list[str],
) -> None:
    (verified if condition else failed).append(name)


def _trusted_endorsements(
    endorsements: EndorsementBundle | None,
    required_categories: list[str],
    missing: list[str],
) -> list[str]:
    values = endorsements.endorsements if endorsements is not None else []
    active = [
        item
        for item in values
        if item.lifecycle in {"active", "grace_period", "emergency_replacement"}
    ]
    categories = {item.endorser_category for item in active}
    for category in required_categories:
        if category not in categories:
            missing.append(f"endorsement_category:{category}")
    return sorted(item.endorsement_id for item in active)
