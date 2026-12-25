"""Offline verification dispatch for native v4.8 attestation artifacts."""

from __future__ import annotations

from collections.abc import Callable
from typing import cast

from pydantic import BaseModel, ValidationError

from codetrials.attestation.appraisal import (
    RuntimeAttestationResult,
    verify_runtime_attestation_result,
)
from codetrials.attestation.composite import (
    CompositeAttestationResult,
    verify_composite_result,
)
from codetrials.attestation.identity import AttestedWorkloadIdentity
from codetrials.attestation.manifests import (
    RuntimeReferenceManifest,
    verify_runtime_manifest,
)
from codetrials.attestation.provenance import (
    ProvenanceVerificationResult,
)
from codetrials.attestation.provenance.verification import verify_result
from codetrials.attestation.receipts import (
    AttestedExecutionReceipt,
    verify_execution_receipt,
)
from codetrials.attestation.references import (
    ReferenceAppraisalBundle,
    verify_reference_appraisal,
)
from codetrials.attestation.secrets import (
    SecretReleaseReceipt,
    verify_secret_release_receipt,
)
from codetrials.exchange.signing import (
    FixtureProvider,
    SigningProvider,
    verifier_from_public_hex,
)
from codetrials.standard import StandardVerifierResult

Verifier = Callable[[BaseModel, SigningProvider], bool]


def verify_attestation_payload(
    payload: dict[str, object],
) -> StandardVerifierResult | None:
    """Recognize and verify one native v4.8 artifact using embedded public material."""

    matched = _artifact_model(payload)
    if matched is None:
        return None
    artifact_type, model_type, verify_model = matched
    try:
        artifact = model_type.model_validate(payload)
        verifier = _signer_for(artifact)
        ok = verify_model(artifact, verifier)
    except (TypeError, ValueError, ValidationError):
        ok = False
    return StandardVerifierResult(
        ok=ok,
        artifact_type=artifact_type,
        summary=f"{artifact_type} {'VERIFIED' if ok else 'FAILED'}",
        details=(
            "source-free native v4.8 artifact",
            "signature checked offline from fixture or embedded Ed25519 public material",
        ),
    )


def attestation_verifier_dict(result: StandardVerifierResult) -> dict[str, object]:
    return {
        "ok": result.ok,
        "artifact_type": result.artifact_type,
        "summary": result.summary,
        "details": list(result.details),
    }


def _artifact_model(
    payload: dict[str, object],
) -> tuple[str, type[BaseModel], Verifier] | None:
    if payload.get("result_type") == "provenance_verification_result":
        return (
            "codetrials-provenance-verification-result",
            ProvenanceVerificationResult,
            _verify_provenance,
        )
    if "runtime_id" in payload and "model_digest" in payload:
        return (
            "codetrials-runtime-reference-manifest",
            RuntimeReferenceManifest,
            _verify_manifest,
        )
    if "appraisal_id" in payload and "reference_set_hash" in payload:
        return (
            "codetrials-reference-appraisal-bundle",
            ReferenceAppraisalBundle,
            _verify_reference,
        )
    if "composite_evidence_hash" in payload and "component_outcomes" in payload:
        return (
            "codetrials-composite-attestation-result",
            CompositeAttestationResult,
            _verify_composite,
        )
    if "result_id" in payload and "verified_claims" in payload:
        return (
            "codetrials-runtime-attestation-result",
            RuntimeAttestationResult,
            _verify_runtime_result,
        )
    if "identity_id" in payload and "workload_public_key_hash" in payload:
        return (
            "codetrials-attested-workload-identity",
            AttestedWorkloadIdentity,
            _verify_signed_payload,
        )
    if "secret_reference_hash" in payload and "lease" in payload:
        return (
            "codetrials-secret-release-receipt",
            SecretReleaseReceipt,
            _verify_secret_receipt,
        )
    if "execution_type" in payload and "action_permit_hash" in payload:
        return (
            "codetrials-attested-execution-receipt",
            AttestedExecutionReceipt,
            _verify_execution,
        )
    return None


def _signer_for(artifact: BaseModel) -> SigningProvider:
    signer = getattr(artifact, "signer", None)
    if not isinstance(signer, dict):
        raise ValueError("artifact signer material is missing")
    material = cast("dict[str, object]", signer)
    algorithm = material.get("algorithm")
    if algorithm == "fixture":
        return FixtureProvider(key_id_value=str(material.get("key_id", "fixture-key")))
    if algorithm == "ed25519":
        key = material.get("public_key_hex")
        if not isinstance(key, str):
            raise ValueError("Ed25519 public key is missing")
        return verifier_from_public_hex(key)
    raise ValueError("unsupported or non-portable signing algorithm")


def _verify_provenance(model: BaseModel, provider: SigningProvider) -> bool:
    return verify_result(cast("ProvenanceVerificationResult", model), provider)


def _verify_manifest(model: BaseModel, provider: SigningProvider) -> bool:
    return verify_runtime_manifest(cast("RuntimeReferenceManifest", model), provider)


def _verify_reference(model: BaseModel, provider: SigningProvider) -> bool:
    return verify_reference_appraisal(cast("ReferenceAppraisalBundle", model), provider)


def _verify_composite(model: BaseModel, provider: SigningProvider) -> bool:
    return verify_composite_result(cast("CompositeAttestationResult", model), provider)


def _verify_runtime_result(model: BaseModel, provider: SigningProvider) -> bool:
    return verify_runtime_attestation_result(cast("RuntimeAttestationResult", model), provider)


def _verify_signed_payload(model: BaseModel, provider: SigningProvider) -> bool:
    payload = cast(
        "dict[str, object]",
        model.model_dump(mode="json", exclude={"signer", "signature"}),
    )
    return provider.verify(payload, str(getattr(model, "signature", "")))


def _verify_secret_receipt(model: BaseModel, provider: SigningProvider) -> bool:
    return verify_secret_release_receipt(cast("SecretReleaseReceipt", model), provider)


def _verify_execution(model: BaseModel, provider: SigningProvider) -> bool:
    receipt = cast("AttestedExecutionReceipt", model)
    return verify_execution_receipt(receipt, provider).valid


__all__ = ["attestation_verifier_dict", "verify_attestation_payload"]
