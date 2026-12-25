"""SLSA 1.2, in-toto 1.2, OCI, SBOM, and provenance-chain appraisal."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from typing import cast

from codetrials.attestation.provenance.models import (
    ArtifactIdentity,
    ProvenanceVerificationResult,
)
from codetrials.exchange.common import canonical, hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider

SLSA_PROVENANCE_V1 = "https://slsa.dev/provenance/v1"
INTOTO_STATEMENTS = frozenset({"https://in-toto.io/Statement/v1", "https://in-toto.io/Statement/v2"})
KNOWN_PREDICATES = frozenset({
    SLSA_PROVENANCE_V1,
    "https://spdx.dev/Document",
    "https://cyclonedx.org/bom",
})


def verify_provenance(
    artifact: ArtifactIdentity,
    document: Mapping[str, object],
    *,
    expected_builder: str | None = None,
    provider: SigningProvider | None = None,
) -> ProvenanceVerificationResult:
    """Verify a source-free provenance projection and sign the appraisal.

    Signature verification is fail-closed when a signed fixture is supplied. A
    document without authentication can only be verified with limitations.
    """

    statement = _statement(document)
    verified: list[str] = []
    failed: list[str] = []
    limitations: list[str] = []
    formats: list[str] = []
    _verify_intoto(statement, verified, failed, limitations, formats)
    _verify_subject(statement, artifact, verified, failed)
    predicate = _mapping(statement.get("predicate"))
    if statement.get("predicateType") == SLSA_PROVENANCE_V1:
        formats.append("slsa_provenance_v1")
        _verify_slsa(predicate, expected_builder, verified, failed)
    oci = _mapping(document.get("oci_manifest"))
    if artifact.artifact_type == "oci_image":
        formats.append("oci_image_manifest_v1")
        _verify_oci(oci, verified, failed)
    sbom_hash = _verify_sbom(document.get("sbom"), verified, limitations, formats)
    _verify_document_signature(document, provider, verified, failed, limitations)
    chain_hash = _chain_hash(artifact, statement, oci, sbom_hash)
    status = (
        "verification_failed"
        if failed
        else "verified_with_limitations" if limitations else "verified"
    )
    signer = provider or FixtureProvider()
    unsigned = ProvenanceVerificationResult(
        artifact_id=artifact.artifact_id,
        artifact_digest=artifact.digest,
        status=status,
        formats=sorted(set(formats)),
        verified_claims=sorted(set(verified)),
        failed_claims=sorted(set(failed)),
        limitations=sorted(set(limitations)),
        chain_hash=chain_hash,
        sbom_hash=sbom_hash,
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_result(result: ProvenanceVerificationResult, provider: SigningProvider) -> bool:
    return provider.verify(result.signed_payload(), result.signature)


def _statement(document: Mapping[str, object]) -> Mapping[str, object]:
    candidate = document.get("statement", document)
    return _mapping(candidate)


def _verify_intoto(
    statement: Mapping[str, object],
    verified: list[str], failed: list[str], limitations: list[str], formats: list[str],
) -> None:
    statement_type = str(statement.get("_type", ""))
    if statement_type not in INTOTO_STATEMENTS:
        failed.append("intoto_statement_type")
        return
    formats.append("in_toto_attestation_framework_1_2")
    verified.append("intoto_statement_type")
    predicate_type = str(statement.get("predicateType", ""))
    if not predicate_type:
        failed.append("intoto_predicate_type")
    elif predicate_type in KNOWN_PREDICATES:
        verified.append("known_predicate_type")
    else:
        limitations.append("unknown_predicate_not_appraised")


def _verify_subject(
    statement: Mapping[str, object], artifact: ArtifactIdentity,
    verified: list[str], failed: list[str],
) -> None:
    subjects = statement.get("subject")
    if not isinstance(subjects, list):
        failed.append("subject_missing")
        return
    algorithm, expected = artifact.digest.split(":", 1)
    matches = False
    for item in cast("list[object]", subjects):
        if not isinstance(item, Mapping):
            continue
        subject = cast("Mapping[str, object]", item)
        if _mapping(subject.get("digest")).get(algorithm) == expected:
            matches = True
            break
    (verified if matches else failed).append("subject_digest")


def _verify_slsa(
    predicate: Mapping[str, object], expected_builder: str | None,
    verified: list[str], failed: list[str],
) -> None:
    build = _mapping(predicate.get("buildDefinition"))
    run = _mapping(predicate.get("runDetails"))
    builder = _mapping(run.get("builder"))
    checks = {
        "builder_identity": bool(builder.get("id")),
        "build_type": bool(build.get("buildType")),
        "materials": isinstance(build.get("resolvedDependencies"), list),
        "invocation": isinstance(build.get("externalParameters"), Mapping),
        "completeness": isinstance(_mapping(run.get("metadata")).get("invocationId"), str),
    }
    if expected_builder is not None:
        checks["expected_builder_policy"] = builder.get("id") == expected_builder
    for claim, valid in checks.items():
        (verified if valid else failed).append(claim)


def _verify_oci(manifest: Mapping[str, object], verified: list[str], failed: list[str]) -> None:
    descriptor_keys = ("mediaType", "digest", "size")
    config = _mapping(manifest.get("config"))
    layers = manifest.get("layers")
    valid_layers = isinstance(layers, list) and all(
        isinstance(layer, Mapping) and all(key in layer for key in descriptor_keys)
        for layer in cast("list[object]", layers or [])
    )
    checks = {
        "oci_schema_version": manifest.get("schemaVersion") == 2,
        "oci_media_type": manifest.get("mediaType") == "application/vnd.oci.image.manifest.v1+json",
        "oci_config_descriptor": all(key in config for key in descriptor_keys),
        "oci_layer_descriptors": valid_layers,
    }
    for claim, valid in checks.items():
        (verified if valid else failed).append(claim)


def _verify_sbom(
    value: object, verified: list[str], limitations: list[str], formats: list[str],
) -> str | None:
    if not isinstance(value, Mapping):
        limitations.append("sbom_not_supplied")
        return None
    sbom = cast("Mapping[str, object]", value)
    if sbom.get("spdxVersion"):
        formats.append("spdx")
    elif sbom.get("bomFormat") == "CycloneDX":
        formats.append("cyclonedx")
    else:
        limitations.append("unknown_sbom_format")
    verified.append("sbom_linked")
    return "sha256:" + hashlib.sha256(canonical(sbom).encode()).hexdigest()


def _verify_document_signature(
    document: Mapping[str, object], provider: SigningProvider | None,
    verified: list[str], failed: list[str], limitations: list[str],
) -> None:
    signature = document.get("signature")
    if signature is None:
        limitations.append("provenance_signature_not_supplied")
    elif provider is None:
        failed.append("provenance_signature_provider_missing")
    else:
        payload = {key: value for key, value in document.items() if key != "signature"}
        (verified if provider.verify(payload, str(signature)) else failed).append(
            "provenance_signature"
        )


def _chain_hash(
    artifact: ArtifactIdentity, statement: Mapping[str, object],
    oci: Mapping[str, object], sbom_hash: str | None,
) -> str:
    return hash_obj({
        "source_revision": _mapping(statement.get("predicate")).get("buildDefinition"),
        "build_invocation": statement.get("predicateType"),
        "artifact": artifact.model_dump(mode="json"),
        "oci_manifest": oci,
        "sbom_hash": sbom_hash,
        "runtime_measurement": artifact.digest,
    })


def _mapping(value: object) -> Mapping[str, object]:
    return cast("Mapping[str, object]", value) if isinstance(value, Mapping) else {}
