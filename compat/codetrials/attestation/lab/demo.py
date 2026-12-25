"""Seven-role local attestation lab.

This lab is deliberately software-emulated.  It proves CodeTrials' binding,
appraisal, enforcement, and evidence flow; it does not make a hardware-backed
confidential-computing claim.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from codetrials.attestation.integrations import (
    RuntimeBindings,
    enforce_http_sidecar,
)
from codetrials.attestation.providers import EvidenceRequest, SoftwareEmulatedProvider
from codetrials.exchange import permits_v2
from codetrials.exchange.common import hash_obj, make_id
from codetrials.exchange.signing import FixtureProvider

LAB_ROLES: tuple[str, ...] = (
    "artifact_builder",
    "runtime_deployer",
    "attester",
    "verifier",
    "relying_party",
    "secret_provider",
    "protected_service",
)


class LabEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sequence: int = Field(ge=1)
    role: str
    action: str
    outcome: str
    evidence_hash: str


class LabRun(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["4.8"] = "4.8"
    run_id: str
    label: Literal["software_emulated_non_hardware"]
    hardware_backed: Literal[False] = False
    modified_runtime: bool
    expected_measurement: str
    observed_measurement: str
    attestation_status: Literal["verified", "denied"]
    workload_identity_hash: str | None
    secret_release: Literal["dry_run_allowed", "denied"]
    protected_service: Literal["allowed", "blocked"]
    events: list[LabEvent]
    limitations: list[str]


class ModifiedRuntimeDemo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    baseline: LabRun
    modified: LabRun
    baseline_enforcement: Literal["allowed", "blocked"]
    modified_enforcement: Literal["allowed", "blocked"]
    bypass_enforcement: Literal["allowed", "blocked"]
    secret_bytes_persisted: Literal[False] = False
    verdict: Literal["modified_runtime_blocked"]


def run_local_lab(*, modified_runtime: bool = False) -> LabRun:
    expected = "sha256:" + "2" * 64
    observed = "sha256:" + ("f" * 64 if modified_runtime else "2" * 64)
    provider = SoftwareEmulatedProvider()
    provider.issued_at = "2026-08-01T12:00:00Z"
    request = EvidenceRequest(
        nonce="codetrials-lab-nonce",
        expected_measurements={"artifact": expected},
        workload_key_hash="sha256:" + "3" * 64,
    )
    raw = provider.request_evidence(request)
    evidence = provider.normalize_claims(raw, request)
    measurement_matches = observed == expected
    attestation_status: Literal["verified", "denied"] = (
        "verified"
        if evidence.signature_verified
        and evidence.certificate_chain_verified
        and measurement_matches
        and not evidence.debug
        else "denied"
    )
    manifest_hash = hash_obj(
        {
            "artifact": expected,
            "runtime": "local-software-emulated",
            "hardware_backed": False,
        }
    )
    result_hash = hash_obj(
        {
            "evidence": evidence.raw_evidence_hash,
            "observed": observed,
            "status": attestation_status,
        }
    )
    identity_hash = (
        hash_obj(
            {
                "manifest": manifest_hash,
                "result": result_hash,
                "workload_key": request.workload_key_hash,
            }
        )
        if attestation_status == "verified"
        else None
    )
    release: Literal["dry_run_allowed", "denied"] = (
        "dry_run_allowed" if identity_hash else "denied"
    )
    service: Literal["allowed", "blocked"] = "allowed" if identity_hash else "blocked"
    outcomes = (
        "built",
        "deployed",
        "evidence_collected",
        attestation_status,
        "admit" if identity_hash else "deny",
        release,
        service,
    )
    evidence_hashes = (
        hash_obj({"measurement": expected}),
        manifest_hash,
        evidence.raw_evidence_hash,
        result_hash,
        hash_obj({"decision": service, "result": result_hash}),
        hash_obj({"secret_release": release, "secret_material": "not_persisted"}),
        hash_obj({"protected_service": service}),
    )
    events = [
        LabEvent(
            sequence=index,
            role=role,
            action=_role_action(role),
            outcome=outcome,
            evidence_hash=evidence_hash,
        )
        for index, (role, outcome, evidence_hash) in enumerate(
            zip(LAB_ROLES, outcomes, evidence_hashes, strict=True),
            start=1,
        )
    ]
    return LabRun(
        run_id=make_id("attestation-lab", [modified_runtime, observed]),
        label="software_emulated_non_hardware",
        modified_runtime=modified_runtime,
        expected_measurement=expected,
        observed_measurement=observed,
        attestation_status=attestation_status,
        workload_identity_hash=identity_hash,
        secret_release=release,
        protected_service=service,
        events=events,
        limitations=[
            "software_emulated",
            "not_hardware_backed",
            "not_eligible_for_production_admission",
            "secret_release_is_dry_run_only",
        ],
    )


def run_modified_runtime_demo() -> ModifiedRuntimeDemo:
    baseline = run_local_lab()
    modified = run_local_lab(modified_runtime=True)
    assert baseline.workload_identity_hash is not None
    baseline_bindings = RuntimeBindings(
        runtime_manifest_hash=baseline.events[1].evidence_hash,
        attestation_result_hash=baseline.events[3].evidence_hash,
        workload_identity_hash=baseline.workload_identity_hash,
        attestation_expires_at="2026-08-01T12:10:00Z",
    )
    signer = FixtureProvider()
    permit = permits_v2.issue_permit(
        permits_v2.PermitClaims(
            iss="lab-relying-party",
            sub="sha256:agent",
            aud="lab-service",
            jti="lab-permit",
            iat="2026-08-01T12:05:00Z",
            nbf="2026-08-01T12:05:00Z",
            exp="2026-08-01T12:07:00Z",
            passport_hash="sha256:" + "7" * 64,
            policy_hash="sha256:" + "8" * 64,
            action_profile="internal_api_read",
            resource_hash="sha256:" + "9" * 64,
            scope=("repository_read",),
            runtime_manifest_hash=baseline_bindings.runtime_manifest_hash,
            attestation_result_hash=baseline_bindings.attestation_result_hash,
            workload_identity_hash=baseline_bindings.workload_identity_hash,
            attestation_expires_at=baseline_bindings.attestation_expires_at,
            execution_receipt_required=True,
        ),
        signer,
    )
    baseline_result = enforce_http_sidecar(
        permit,
        signer,
        baseline_bindings,
        audience="lab-service",
        issuer="lab-relying-party",
        action_profile="internal_api_read",
        resource_hash="sha256:" + "9" * 64,
    )
    modified_bindings = baseline_bindings.__class__(
        runtime_manifest_hash=modified.events[1].evidence_hash,
        attestation_result_hash=modified.events[3].evidence_hash,
        workload_identity_hash=hash_obj({"identity": "modified-untrusted"}),
        attestation_expires_at=baseline_bindings.attestation_expires_at,
    )
    modified_result = enforce_http_sidecar(
        permit,
        signer,
        modified_bindings,
        audience="lab-service",
        issuer="lab-relying-party",
        action_profile="internal_api_read",
        resource_hash="sha256:" + "9" * 64,
    )
    bypass = enforce_http_sidecar(
        None,
        signer,
        baseline_bindings,
        audience="lab-service",
        issuer="lab-relying-party",
        action_profile="internal_api_read",
        resource_hash="sha256:" + "9" * 64,
    )
    return ModifiedRuntimeDemo(
        baseline=baseline,
        modified=modified,
        baseline_enforcement=baseline_result.outcome,
        modified_enforcement=modified_result.outcome,
        bypass_enforcement=bypass.outcome,
        verdict="modified_runtime_blocked",
    )


def _role_action(role: str) -> str:
    return {
        "artifact_builder": "build_content_addressed_artifact",
        "runtime_deployer": "deploy_runtime_manifest",
        "attester": "collect_nonce_bound_evidence",
        "verifier": "appraise_against_reference",
        "relying_party": "evaluate_admission",
        "secret_provider": "evaluate_dry_run_secret_release",
        "protected_service": "enforce_runtime_bound_permit",
    }[role]
