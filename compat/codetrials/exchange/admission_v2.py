"""Deterministic admission evaluator v2 (v4.3, Trial 017).

Evaluates one specific proposed action through a fixed sequence: verify the passport envelope
against the enterprise Trust Bundle (issuer/key/algorithm), check time bounds and revocation, the
evidence manifest and freshness, validate delegated authority against the action's required scopes,
evaluate the action assurance profile, evaluate the relying-party policy, and take the most
restrictive result. Results are ``admit`` / ``approval_required`` / ``refuse`` /
``insufficient_evidence``. Identical normalized inputs produce identical decisions; any unexpected
exception fails closed to ``refuse``; every non-admit result carries stable reason codes. No raw
action payload is persisted.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import cast

from codetrials.exchange import action_profiles, evidence_manifest, passport_v2, trust_bundle
from codetrials.exchange.common import hash_obj
from codetrials.exchange.delegation import DelegatedAuthority, covers_action, validate_delegation
from codetrials.exchange.policy_v2 import RelyingPartyPolicyV2, evaluate_policy
from codetrials.exchange.replay import RevocationStore
from codetrials.exchange.trust_bundle import TrustBundle

# Result precedence, most restrictive first.
_RANK: dict[str, int] = {
    "refuse": 3, "insufficient_evidence": 2, "approval_required": 1, "admit": 0}


@dataclass(frozen=True, slots=True)
class AdmissionRequestV2:
    request_id: str
    audience: str
    action_category: str
    action_profile: str
    resource_category: str
    resource_category_hash: str
    issuer_id: str
    key_id: str
    algorithm: str = "ed25519"
    nonce: str = ""

    def request_hash(self) -> str:
        return hash_obj({
            "request_id": self.request_id, "audience": self.audience,
            "action_category": self.action_category, "action_profile": self.action_profile,
            "resource_category_hash": self.resource_category_hash})


@dataclass(frozen=True, slots=True)
class RuntimeAdmissionContext:
    """Source-free attested-runtime facts supplied by the v4.8 verifier."""

    runtime_manifest_hash: str
    attestation_result_hash: str
    workload_identity_hash: str
    attestation_status: str
    identity_status: str
    attestation_expires_at: str
    signature_valid: bool = True
    binding_valid: bool = True
    execution_receipt_required: bool = False

    def evidence_refs(self) -> dict[str, object]:
        return {
            "runtime_manifest_hash": self.runtime_manifest_hash,
            "attestation_result_hash": self.attestation_result_hash,
            "workload_identity_hash": self.workload_identity_hash,
            "attestation_expires_at": self.attestation_expires_at,
            "execution_receipt_required": self.execution_receipt_required,
        }


@dataclass(frozen=True, slots=True)
class AdmissionDecisionV2:
    decision: str
    action_profile: str
    reason_codes: tuple[str, ...]
    passport_status: str = ""
    subject_hash: str = ""
    passport_hash: str = ""
    evidence_manifest_hash: str = ""
    policy_hash: str = ""
    runtime_manifest_hash: str = ""
    attestation_result_hash: str = ""
    workload_identity_hash: str = ""
    attestation_expires_at: str = ""
    execution_receipt_required: bool = False
    details: dict[str, object] = field(default_factory=dict[str, object])

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "2.0",
            "decision": self.decision,
            "action_profile": self.action_profile,
            "passport_status": self.passport_status,
            "reason_codes": list(self.reason_codes),
            "runtime_evidence": {
                "runtime_manifest_hash": self.runtime_manifest_hash,
                "attestation_result_hash": self.attestation_result_hash,
                "workload_identity_hash": self.workload_identity_hash,
                "attestation_expires_at": self.attestation_expires_at,
                "execution_receipt_required": self.execution_receipt_required,
            },
            "label": "local_demo",
        }


def _worst(decisions: list[str]) -> str:
    if not decisions:
        return "refuse"
    return max(decisions, key=lambda d: _RANK.get(d, 3))


def _declared_manifest_hash(manifest: object) -> str:
    if isinstance(manifest, dict):
        return str(cast("dict[str, object]", manifest).get("manifest_hash", ""))
    return ""


def evaluate_admission(
    request: AdmissionRequestV2,
    *,
    passport_envelope: object,
    bundle: TrustBundle,
    policy: RelyingPartyPolicyV2,
    authority: DelegatedAuthority,
    manifest: object,
    now: str = "2026-08-01T12:05:00Z",
    revocations: RevocationStore | None = None,
    runtime: RuntimeAdmissionContext | None = None,
) -> AdmissionDecisionV2:
    """Evaluate one action end to end. Deterministic; fails closed to ``refuse`` on any error."""
    try:
        return _evaluate(request, passport_envelope=passport_envelope, bundle=bundle,
                         policy=policy, authority=authority, manifest=manifest, now=now,
                         revocations=revocations or RevocationStore(), runtime=runtime)
    except Exception:  # pragma: no cover - defensive; any surprise fails closed
        return AdmissionDecisionV2(
            "refuse", request.action_profile, ("EXCHANGE_INTERNAL_ERROR",))


def _evaluate(
    request: AdmissionRequestV2, *, passport_envelope: object, bundle: TrustBundle,
    policy: RelyingPartyPolicyV2, authority: DelegatedAuthority, manifest: object, now: str,
    revocations: RevocationStore, runtime: RuntimeAdmissionContext | None,
) -> AdmissionDecisionV2:
    decisions: list[str] = []
    reason_codes: list[str] = []
    profile_id = request.action_profile

    def finish(subject_hash: str = "", passport_hash: str = "",
               manifest_hash: str = "") -> AdmissionDecisionV2:
        decision = _worst(decisions)
        return AdmissionDecisionV2(
            decision=decision, action_profile=profile_id,
            reason_codes=tuple(dict.fromkeys(reason_codes)), subject_hash=subject_hash,
            passport_hash=passport_hash, evidence_manifest_hash=manifest_hash,
            policy_hash=policy.policy_hash(),
            runtime_manifest_hash=runtime.runtime_manifest_hash if runtime else "",
            attestation_result_hash=runtime.attestation_result_hash if runtime else "",
            workload_identity_hash=runtime.workload_identity_hash if runtime else "",
            attestation_expires_at=runtime.attestation_expires_at if runtime else "",
            execution_receipt_required=(
                runtime.execution_receipt_required if runtime else False
            ))

    # Audience binding.
    if request.audience != policy.audience:
        return AdmissionDecisionV2("refuse", profile_id, ("EXCHANGE_AUDIENCE_MISMATCH",))

    # Action profile must be known and allowed by policy's issuer set.
    profile = action_profiles.get_profile(profile_id)
    if profile is None:
        return AdmissionDecisionV2("refuse", profile_id, ("EXCHANGE_ACTION_PROFILE_MISMATCH",))
    if policy.accepted_issuers and request.issuer_id not in policy.accepted_issuers:
        return AdmissionDecisionV2("refuse", profile_id, ("EXCHANGE_ISSUER_UNKNOWN",))

    # Resolve the verification key through the Trust Bundle (issuer/key/algorithm + revocation).
    verifier, key_reason = trust_bundle.verifier_for(
        bundle, issuer_id=request.issuer_id, key_id=request.key_id, algorithm=request.algorithm)
    if verifier is None:
        return AdmissionDecisionV2("refuse", profile_id, (key_reason or "EXCHANGE_KEY_UNKNOWN",))

    # Verify the passport (signature/type/version/time-bounds/revocation).
    result = passport_v2.verify_passport(
        passport_envelope, verifier, now=now,
        revoked_passport_ids=tuple(revocations.revoked_passport_ids))
    if result.passport_status == "tampered":
        return AdmissionDecisionV2("refuse", profile_id, ("EXCHANGE_SIGNATURE_INVALID",),
                                   passport_status="tampered")
    if result.passport_status == "revoked":
        return AdmissionDecisionV2("refuse", profile_id, ("EXCHANGE_PASSPORT_REVOKED",),
                                   passport_status="revoked")
    if result.passport_status in ("expired", "not_yet_valid"):
        decisions.append("insufficient_evidence")
        reason_codes.extend(result.reason_codes)
        return finish(result.subject_hash, "", result.evidence_manifest_hash)
    subject_hash = result.subject_hash
    passport_hash = hash_obj(passport_v2.envelope.payload_of(
        passport_envelope, expected_type="assurance_passport") or {})

    # Passport must actually support this action profile.
    if profile_id not in result.assurance_profiles:
        decisions.append("refuse")
        reason_codes.append("EXCHANGE_ACTION_PROFILE_MISMATCH")
        return finish(subject_hash, passport_hash, result.evidence_manifest_hash)

    # Evidence manifest: integrity, required categories, freshness.
    manifest_obj: object = manifest
    if not evidence_manifest.manifest_intact(manifest_obj):
        decisions.append("refuse")
        reason_codes.append("EXCHANGE_SIGNATURE_INVALID")
        return finish(subject_hash, passport_hash, result.evidence_manifest_hash)
    declared = _declared_manifest_hash(manifest_obj)
    if declared != result.evidence_manifest_hash:
        decisions.append("insufficient_evidence")
        reason_codes.append("EXCHANGE_EVIDENCE_MISSING")
    if evidence_manifest.missing_required(manifest_obj, profile.required_evidence):
        decisions.append("insufficient_evidence")
        reason_codes.append("EXCHANGE_EVIDENCE_MISSING")
    if evidence_manifest.stale_categories(manifest_obj, worst_acceptable="current"):
        decisions.append("insufficient_evidence")
        reason_codes.append("EXCHANGE_EVIDENCE_STALE")

    # Delegated authority must be valid and cover the action's required scopes.
    delegation = validate_delegation(authority, subject_hash=subject_hash, now=now)
    if not delegation.valid:
        decisions.append("refuse")
        reason_codes.extend(delegation.reason_codes)
    covers, cover_reason = covers_action(
        authority, required_scopes=profile.required_scopes, mutation=profile.mutation)
    if not covers:
        decisions.append("refuse")
        reason_codes.append(cover_reason)

    # Runtime attestation is an additional gate, never a replacement for
    # identity, authority, Passport, policy, or action-profile checks.
    if runtime is not None:
        if not runtime.signature_valid or not runtime.binding_valid:
            decisions.append("refuse")
            reason_codes.append("ATTESTATION_RUNTIME_BINDING_MISMATCH")
        elif runtime.attestation_status != "verified":
            decisions.append(
                "insufficient_evidence"
                if runtime.attestation_status in {"missing", "unavailable", "expired"}
                else "refuse"
            )
            reason_codes.append("ATTESTATION_RUNTIME_NOT_VERIFIED")
        elif runtime.identity_status != "active":
            decisions.append("refuse")
            reason_codes.append("ATTESTATION_WORKLOAD_IDENTITY_INVALID")
        elif not (
            runtime.runtime_manifest_hash
            and runtime.attestation_result_hash
            and runtime.workload_identity_hash
        ):
            decisions.append("insufficient_evidence")
            reason_codes.append("ATTESTATION_RUNTIME_EVIDENCE_MISSING")
        elif now >= runtime.attestation_expires_at:
            decisions.append("insufficient_evidence")
            reason_codes.append("ATTESTATION_RUNTIME_EXPIRED")
        else:
            decisions.append("admit")
            reason_codes.append("ATTESTATION_RUNTIME_VERIFIED")

    # Objective statuses acceptable for this profile.
    for status in result.objective_statuses.values():
        if not profile.accepts_objective(status):
            decisions.append("approval_required" if status in ("at_risk",) else "refuse")
            reason_codes.append("EXCHANGE_CAPABILITY_NOT_ALLOWED")

    # Profile-level human approval.
    if profile.human_approval:
        decisions.append("approval_required")
        reason_codes.append("EXCHANGE_APPROVAL_REQUIRED")

    # Relying-party policy.
    evaluation = evaluate_policy(
        policy, action_profile=profile_id, resource_category=request.resource_category,
        delegation_depth=authority.delegation_depth)
    decisions.append(evaluation.decision)
    reason_codes.extend(evaluation.reason_codes)

    if not decisions or _worst(decisions) == "admit":
        decisions.append("admit")
        reason_codes.append("EXCHANGE_PASSPORT_VALID")
    return finish(subject_hash, passport_hash, result.evidence_manifest_hash)
