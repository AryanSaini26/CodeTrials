"""Runtime-bound admission for MCP, A2A, GitHub/CI, and HTTP sidecars.

The adapters intentionally remain small.  They reuse the v4.3 admission evaluator,
Action Permit, Decision Receipt, signing, and replay ledger instead of creating a
parallel authorization system.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from codetrials.exchange import admission_v2, permits_v2, receipts_v2
from codetrials.exchange.admission_v2 import (
    AdmissionDecisionV2,
    AdmissionRequestV2,
    RuntimeAdmissionContext,
)
from codetrials.exchange.delegation import DelegatedAuthority
from codetrials.exchange.policy_v2 import RelyingPartyPolicyV2
from codetrials.exchange.replay import ReplayLedger, RevocationStore
from codetrials.exchange.signing import SigningProvider
from codetrials.exchange.trust_bundle import TrustBundle

ProtectedRuntimeSurface = Literal["mcp", "a2a", "github", "ci", "http"]


@dataclass(frozen=True, slots=True)
class RuntimeBindings:
    runtime_manifest_hash: str
    attestation_result_hash: str
    workload_identity_hash: str
    attestation_expires_at: str
    execution_receipt_required: bool = True

    def admission_context(
        self,
        *,
        attestation_status: str = "verified",
        identity_status: str = "active",
        signature_valid: bool = True,
        binding_valid: bool = True,
    ) -> RuntimeAdmissionContext:
        return RuntimeAdmissionContext(
            runtime_manifest_hash=self.runtime_manifest_hash,
            attestation_result_hash=self.attestation_result_hash,
            workload_identity_hash=self.workload_identity_hash,
            attestation_status=attestation_status,
            identity_status=identity_status,
            attestation_expires_at=self.attestation_expires_at,
            signature_valid=signature_valid,
            binding_valid=binding_valid,
            execution_receipt_required=self.execution_receipt_required,
        )


@dataclass(frozen=True, slots=True)
class AttestedAdmissionArtifacts:
    decision: AdmissionDecisionV2
    permit: dict[str, object] | None
    receipt: dict[str, object]


@dataclass(frozen=True, slots=True)
class AttestedEnforcementResult:
    surface: ProtectedRuntimeSurface
    outcome: Literal["allowed", "blocked"]
    reason_codes: tuple[str, ...]
    bypass_detected: bool
    execution_receipt_required: bool
    permit_id: str = ""
    details: dict[str, object] = field(default_factory=dict[str, object])

    @property
    def allowed(self) -> bool:
        return self.outcome == "allowed"

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "4.8",
            "surface": self.surface,
            "outcome": self.outcome,
            "reason_codes": list(self.reason_codes),
            "bypass_detected": self.bypass_detected,
            "execution_receipt_required": self.execution_receipt_required,
            "permit_id_hash_present": bool(self.permit_id),
            "privacy": "source-free runtime enforcement summary",
        }


def admit_attested_runtime(
    request: AdmissionRequestV2,
    bindings: RuntimeBindings,
    *,
    passport_envelope: object,
    bundle: TrustBundle,
    policy: RelyingPartyPolicyV2,
    authority: DelegatedAuthority,
    evidence_manifest: object,
    issuer_id: str,
    permit_signer: SigningProvider,
    now: str = "2026-08-01T12:05:00Z",
    permit_expires_at: str = "2026-08-01T12:07:00Z",
    revocations: RevocationStore | None = None,
    attestation_status: str = "verified",
    identity_status: str = "active",
    signature_valid: bool = True,
    binding_valid: bool = True,
) -> AttestedAdmissionArtifacts:
    """Evaluate every existing gate plus runtime evidence and issue bound artifacts."""

    runtime = bindings.admission_context(
        attestation_status=attestation_status,
        identity_status=identity_status,
        signature_valid=signature_valid,
        binding_valid=binding_valid,
    )
    decision = admission_v2.evaluate_admission(
        request,
        passport_envelope=passport_envelope,
        bundle=bundle,
        policy=policy,
        authority=authority,
        manifest=evidence_manifest,
        now=now,
        revocations=revocations,
        runtime=runtime,
    )
    permit: dict[str, object] | None = None
    if decision.decision == "admit":
        permit = permits_v2.issue_permit(
            permits_v2.PermitClaims(
                iss=issuer_id,
                sub=decision.subject_hash,
                aud=request.audience,
                jti=f"runtime-{request.request_id}",
                iat=now,
                nbf=now,
                exp=min(permit_expires_at, bindings.attestation_expires_at),
                passport_hash=decision.passport_hash,
                policy_hash=decision.policy_hash,
                action_profile=request.action_profile,
                resource_hash=request.resource_category_hash,
                scope=(request.action_category,),
                runtime_manifest_hash=bindings.runtime_manifest_hash,
                attestation_result_hash=bindings.attestation_result_hash,
                workload_identity_hash=bindings.workload_identity_hash,
                attestation_expires_at=bindings.attestation_expires_at,
                execution_receipt_required=bindings.execution_receipt_required,
            ),
            permit_signer,
        )
    receipt = receipts_v2.build_receipt(
        receipts_v2.ReceiptSpec(
            receipt_id=f"runtime-decision-{request.request_id}",
            admission_request_hash=request.request_hash(),
            subject_agent_hash=decision.subject_hash,
            passport_hash=decision.passport_hash,
            evidence_manifest_hash=decision.evidence_manifest_hash,
            policy_hash=decision.policy_hash,
            action_category=request.action_category,
            resource_category_hash=request.resource_category_hash,
            decision=decision.decision,
            reason_codes=decision.reason_codes,
            relying_party_issuer=issuer_id,
            permit_ref=permits_v2.permit_id(permit) if permit else "",
            runtime_manifest_hash=bindings.runtime_manifest_hash,
            attestation_result_hash=bindings.attestation_result_hash,
            workload_identity_hash=bindings.workload_identity_hash,
            attestation_expires_at=bindings.attestation_expires_at,
            execution_receipt_required=bindings.execution_receipt_required,
        ),
        permit_signer,
    )
    return AttestedAdmissionArtifacts(decision=decision, permit=permit, receipt=receipt)


def enforce_attested_surface(
    surface: ProtectedRuntimeSurface,
    permit: object,
    verifier: SigningProvider,
    bindings: RuntimeBindings,
    *,
    audience: str,
    issuer: str,
    action_profile: str,
    resource_hash: str,
    now: str = "2026-08-01T12:06:00Z",
    replay_ledger: ReplayLedger | None = None,
    reached_protected_endpoint: bool = True,
) -> AttestedEnforcementResult:
    """Verify a runtime-bound permit at the last enforceable boundary."""

    if not reached_protected_endpoint:
        return _blocked(surface, ("ATTESTATION_ENFORCEMENT_PATH_MISSING",), bypass=True)
    if permit is None:
        return _blocked(surface, ("EXCHANGE_BYPASS_DETECTED",), bypass=True)
    verification = permits_v2.verify_permit(
        permit,
        verifier,
        audience=audience,
        issuer=issuer,
        action_profile=action_profile,
        resource_hash=resource_hash,
        runtime_manifest_hash=bindings.runtime_manifest_hash,
        attestation_result_hash=bindings.attestation_result_hash,
        workload_identity_hash=bindings.workload_identity_hash,
        now=now,
    )
    if not verification.ok:
        bypass = verification.permit_status in {"mismatch", "wrong_type"}
        codes = (
            *verification.reason_codes,
            *(("EXCHANGE_BYPASS_DETECTED",) if bypass else ()),
        )
        return _blocked(surface, tuple(dict.fromkeys(codes)), bypass=bypass)
    if replay_ledger is not None and not replay_ledger.consume(
        verification.jti,
        max_use=verification.max_use,
    ):
        return _blocked(surface, ("EXCHANGE_PERMIT_REPLAY",), bypass=False)
    return AttestedEnforcementResult(
        surface=surface,
        outcome="allowed",
        reason_codes=("EXCHANGE_PERMIT_VALID", "ATTESTATION_RUNTIME_VERIFIED"),
        bypass_detected=False,
        execution_receipt_required=verification.execution_receipt_required,
        permit_id=verification.jti,
    )


def enforce_mcp_attested_tool(
    permit: object,
    verifier: SigningProvider,
    bindings: RuntimeBindings,
    *,
    audience: str,
    issuer: str,
    action_profile: str,
    resource_hash: str,
    now: str = "2026-08-01T12:06:00Z",
    replay_ledger: ReplayLedger | None = None,
    reached_protected_endpoint: bool = True,
) -> AttestedEnforcementResult:
    return enforce_attested_surface(
        "mcp",
        permit,
        verifier,
        bindings,
        audience=audience,
        issuer=issuer,
        action_profile=action_profile,
        resource_hash=resource_hash,
        now=now,
        replay_ledger=replay_ledger,
        reached_protected_endpoint=reached_protected_endpoint,
    )


def enforce_a2a_attested_task(
    permit: object,
    verifier: SigningProvider,
    bindings: RuntimeBindings,
    *,
    audience: str,
    issuer: str,
    action_profile: str,
    resource_hash: str,
    now: str = "2026-08-01T12:06:00Z",
    replay_ledger: ReplayLedger | None = None,
    reached_protected_endpoint: bool = True,
) -> AttestedEnforcementResult:
    return enforce_attested_surface(
        "a2a",
        permit,
        verifier,
        bindings,
        audience=audience,
        issuer=issuer,
        action_profile=action_profile,
        resource_hash=resource_hash,
        now=now,
        replay_ledger=replay_ledger,
        reached_protected_endpoint=reached_protected_endpoint,
    )


def enforce_attested_runner(
    surface: Literal["github", "ci"],
    permit: object,
    verifier: SigningProvider,
    bindings: RuntimeBindings,
    *,
    audience: str,
    issuer: str,
    action_profile: str,
    resource_hash: str,
    now: str = "2026-08-01T12:06:00Z",
    replay_ledger: ReplayLedger | None = None,
    reached_protected_endpoint: bool = True,
) -> AttestedEnforcementResult:
    return enforce_attested_surface(
        surface,
        permit,
        verifier,
        bindings,
        audience=audience,
        issuer=issuer,
        action_profile=action_profile,
        resource_hash=resource_hash,
        now=now,
        replay_ledger=replay_ledger,
        reached_protected_endpoint=reached_protected_endpoint,
    )


def enforce_http_sidecar(
    permit: object,
    verifier: SigningProvider,
    bindings: RuntimeBindings,
    *,
    audience: str,
    issuer: str,
    action_profile: str,
    resource_hash: str,
    now: str = "2026-08-01T12:06:00Z",
    replay_ledger: ReplayLedger | None = None,
    reached_protected_endpoint: bool = True,
) -> AttestedEnforcementResult:
    return enforce_attested_surface(
        "http",
        permit,
        verifier,
        bindings,
        audience=audience,
        issuer=issuer,
        action_profile=action_profile,
        resource_hash=resource_hash,
        now=now,
        replay_ledger=replay_ledger,
        reached_protected_endpoint=reached_protected_endpoint,
    )


def _blocked(
    surface: ProtectedRuntimeSurface,
    codes: tuple[str, ...],
    *,
    bypass: bool,
) -> AttestedEnforcementResult:
    return AttestedEnforcementResult(
        surface=surface,
        outcome="blocked",
        reason_codes=codes,
        bypass_detected=bypass,
        execution_receipt_required=False,
    )
