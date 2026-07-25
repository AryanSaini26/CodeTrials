from __future__ import annotations

from dataclasses import replace

from codetrials.attestation.integrations import (
    AttestedAdmissionArtifacts,
    RuntimeBindings,
    admit_attested_runtime,
    enforce_a2a_attested_task,
    enforce_attested_runner,
    enforce_http_sidecar,
    enforce_mcp_attested_tool,
)
from codetrials.exchange import (
    evidence_manifest,
    issuers,
    passport_v2,
    policy_v2,
    receipts_v2,
    signing,
    trust_bundle,
)
from codetrials.exchange.admission_v2 import (
    AdmissionRequestV2,
    evaluate_admission,
)
from codetrials.exchange.delegation import DelegatedAuthority
from codetrials.exchange.evidence_manifest import EvidenceEntry
from codetrials.exchange.signing import Ed25519Provider, SigningProvider
from codetrials.exchange.trust_bundle import TrustBundle

_ISSUER = "vendor-a"
_AUDIENCE = "enterprise-runtime"
_RESOURCE = "sha256:" + "a" * 64


def _signer() -> Ed25519Provider:
    return signing.dev_signer(bytes(range(32)))


def _manifest() -> dict[str, object]:
    return evidence_manifest.build_manifest(
        [
            EvidenceEntry("identity", "sha256:id", freshness_status="fresh"),
            EvidenceEntry("change", "sha256:ch", freshness_status="fresh"),
        ]
    )


def _authority() -> DelegatedAuthority:
    return DelegatedAuthority(
        sponsor_category="organization",
        delegator_category="service",
        vendor_id=_ISSUER,
        agent_subject_hash="sha256:agent",
        task_category="runtime_action",
        resource_category="repository",
        granted_scopes=("repository_read",),
    )


def _passport(signer: SigningProvider) -> dict[str, object]:
    return passport_v2.mint_passport(
        passport_v2.PassportSpec(
            passport_id="p-runtime",
            issuer_id=_ISSUER,
            subject=passport_v2.PassportSubject(
                "sha256:agent",
                "coding_agent",
                "sha256:relationship",
            ),
            authority=_authority(),
            evidence_manifest=_manifest(),
            assurance_profiles=("github_metadata_read",),
            objective_statuses={"runtime_assurance": "met"},
        ),
        signer,
    )


def _bundle(signer: Ed25519Provider) -> TrustBundle:
    metadata = issuers.build_issuer_metadata(
        issuer_id=_ISSUER,
        display_category="vendor",
        provider=signer,
    )
    return trust_bundle.import_issuer(
        trust_bundle.TrustBundle(bundle_id="runtime-enterprise"),
        metadata,
    )


def _policy() -> policy_v2.RelyingPartyPolicyV2:
    return policy_v2.RelyingPartyPolicyV2(
        policy_id="runtime-policy",
        audience=_AUDIENCE,
        accepted_issuers=(_ISSUER,),
        rules=(
            policy_v2.PolicyRuleV2(
                "github_metadata_read",
                "admit",
                "repository",
            ),
        ),
    )


def _request() -> AdmissionRequestV2:
    return AdmissionRequestV2(
        request_id="runtime-1",
        audience=_AUDIENCE,
        action_category="repository_read",
        action_profile="github_metadata_read",
        resource_category="repository",
        resource_category_hash=_RESOURCE,
        issuer_id=_ISSUER,
        key_id=_signer().key_id(),
    )


def _bindings(**updates: object) -> RuntimeBindings:
    return RuntimeBindings(
        runtime_manifest_hash=str(
            updates.get("runtime_manifest_hash", "sha256:" + "1" * 64)
        ),
        attestation_result_hash=str(
            updates.get("attestation_result_hash", "sha256:" + "2" * 64)
        ),
        workload_identity_hash=str(
            updates.get("workload_identity_hash", "sha256:" + "3" * 64)
        ),
        attestation_expires_at=str(
            updates.get("attestation_expires_at", "2026-08-01T12:10:00Z")
        ),
        execution_receipt_required=bool(
            updates.get("execution_receipt_required", True)
        ),
    )


def _artifacts() -> tuple[Ed25519Provider, AttestedAdmissionArtifacts]:
    signer = _signer()
    return signer, admit_attested_runtime(
        _request(),
        _bindings(),
        passport_envelope=_passport(signer),
        bundle=_bundle(signer),
        policy=_policy(),
        authority=_authority(),
        evidence_manifest=_manifest(),
        issuer_id=_ISSUER,
        permit_signer=signer,
    )


def test_runtime_is_additive_and_most_restrictive_gate_wins() -> None:
    signer = _signer()
    verified = evaluate_admission(
        _request(),
        passport_envelope=_passport(signer),
        bundle=_bundle(signer),
        policy=_policy(),
        authority=_authority(),
        manifest=_manifest(),
        runtime=_bindings().admission_context(),
    )
    assert verified.decision == "admit"
    assert "ATTESTATION_RUNTIME_VERIFIED" in verified.reason_codes

    denied = evaluate_admission(
        _request(),
        passport_envelope=_passport(signer),
        bundle=_bundle(signer),
        policy=_policy(),
        authority=_authority(),
        manifest=_manifest(),
        runtime=replace(
            _bindings().admission_context(),
            attestation_status="denied",
        ),
    )
    assert denied.decision == "refuse"
    assert "ATTESTATION_RUNTIME_NOT_VERIFIED" in denied.reason_codes


def test_bound_permit_and_decision_receipt_reference_runtime_evidence() -> None:
    signer, artifacts = _artifacts()
    assert artifacts.decision.decision == "admit"
    assert artifacts.permit is not None
    claims = artifacts.permit["claims"]
    assert isinstance(claims, dict)
    assert claims["runtime_manifest_hash"] == _bindings().runtime_manifest_hash
    assert claims["execution_receipt_required"] is True

    receipt = receipts_v2.verify_receipt(artifacts.receipt, signer.verifier_only())
    assert receipt.ok
    refs = receipt.payload["runtime_evidence"]
    assert isinstance(refs, dict)
    assert refs["workload_identity_hash"] == _bindings().workload_identity_hash


def test_all_protocol_adapters_enforce_the_same_runtime_bindings() -> None:
    signer, artifacts = _artifacts()
    assert artifacts.permit is not None
    verifier = signer.verifier_only()
    results = [
        enforce_mcp_attested_tool(
            artifacts.permit,
            verifier,
            _bindings(),
            audience=_AUDIENCE,
            issuer=_ISSUER,
            action_profile="github_metadata_read",
            resource_hash=_RESOURCE,
        ),
        enforce_a2a_attested_task(
            artifacts.permit,
            verifier,
            _bindings(),
            audience=_AUDIENCE,
            issuer=_ISSUER,
            action_profile="github_metadata_read",
            resource_hash=_RESOURCE,
        ),
        enforce_attested_runner(
            "github",
            artifacts.permit,
            verifier,
            _bindings(),
            audience=_AUDIENCE,
            issuer=_ISSUER,
            action_profile="github_metadata_read",
            resource_hash=_RESOURCE,
        ),
        enforce_attested_runner(
            "ci",
            artifacts.permit,
            verifier,
            _bindings(),
            audience=_AUDIENCE,
            issuer=_ISSUER,
            action_profile="github_metadata_read",
            resource_hash=_RESOURCE,
        ),
        enforce_http_sidecar(
            artifacts.permit,
            verifier,
            _bindings(),
            audience=_AUDIENCE,
            issuer=_ISSUER,
            action_profile="github_metadata_read",
            resource_hash=_RESOURCE,
        ),
    ]
    assert all(item.allowed for item in results)
    assert all(item.execution_receipt_required for item in results)


def test_binding_substitution_expiry_and_direct_bypass_fail_closed() -> None:
    signer, artifacts = _artifacts()
    assert artifacts.permit is not None
    mismatch = enforce_mcp_attested_tool(
        artifacts.permit,
        signer.verifier_only(),
        _bindings(workload_identity_hash="sha256:" + "f" * 64),
        audience=_AUDIENCE,
        issuer=_ISSUER,
        action_profile="github_metadata_read",
        resource_hash=_RESOURCE,
    )
    assert not mismatch.allowed
    assert mismatch.bypass_detected
    assert "ATTESTATION_RUNTIME_BINDING_MISMATCH" in mismatch.reason_codes

    expired = enforce_http_sidecar(
        artifacts.permit,
        signer.verifier_only(),
        _bindings(),
        now="2026-08-01T12:11:00Z",
        audience=_AUDIENCE,
        issuer=_ISSUER,
        action_profile="github_metadata_read",
        resource_hash=_RESOURCE,
    )
    assert not expired.allowed
    assert "ATTESTATION_RUNTIME_EXPIRED" in expired.reason_codes

    bypass = enforce_attested_runner(
        "ci",
        None,
        signer.verifier_only(),
        _bindings(),
        audience=_AUDIENCE,
        issuer=_ISSUER,
        action_profile="github_metadata_read",
        resource_hash=_RESOURCE,
    )
    assert not bypass.allowed
    assert bypass.bypass_detected
    assert "EXCHANGE_BYPASS_DETECTED" in bypass.reason_codes
