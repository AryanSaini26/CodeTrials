"""Versioned reference-value, endorsement, and appraisal models."""

from __future__ import annotations

from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field

from codetrials.attestation.manifests import RuntimeReferenceManifest
from codetrials.exchange.common import hash_obj, make_id
from codetrials.exchange.signing import FixtureProvider, SigningProvider

Lifecycle = Literal[
    "active",
    "superseded",
    "revoked",
    "expired",
    "grace_period",
    "emergency_replacement",
]
EndorserCategory = Literal[
    "platform_manufacturer",
    "cloud_provider",
    "image_publisher",
    "model_publisher",
    "tool_publisher",
    "enterprise_owner",
    "security_reviewer",
]


class ReferenceValue(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reference_id: str
    component_type: str
    digest: str
    version: int = Field(ge=1)
    lifecycle: Lifecycle = "active"
    valid_from: str
    valid_until: str
    issuer_hash: str
    limitations: list[str] = Field(default_factory=list)


class ReferenceValueSet(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["4.8"] = "4.8"
    set_id: str
    manifest_hash: str
    values: list[ReferenceValue]
    lifecycle: Lifecycle = "active"
    registry_ids: list[str] = Field(default_factory=list)
    privacy: str = "source-free reference values; component categories and digests only"


class Endorsement(BaseModel):
    model_config = ConfigDict(extra="forbid")
    endorsement_id: str
    endorser_category: EndorserCategory
    endorser_hash: str
    subject_hash: str
    claim_categories: list[str]
    version: int = Field(ge=1)
    lifecycle: Lifecycle = "active"
    valid_from: str
    valid_until: str


class EndorsementBundle(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["4.8"] = "4.8"
    bundle_id: str
    endorsements: list[Endorsement]
    privacy: str = "source-free endorsements; issuer and subject hashes only"


class TrustedReferenceRegistry(BaseModel):
    """Explicit local registry; unlisted sets and endorsers are never trusted."""

    model_config = ConfigDict(extra="forbid")
    registry_id: str
    trusted_set_ids: list[str] = Field(default_factory=list)
    trusted_endorser_hashes: list[str] = Field(default_factory=list)
    revoked_reference_ids: list[str] = Field(default_factory=list)
    revoked_endorsement_ids: list[str] = Field(default_factory=list)
    automatic_discovery: Literal[False] = False
    fail_closed: Literal[True] = True


class ReferenceAppraisalBundle(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["4.8"] = "4.8"
    appraisal_id: str
    reference_set_hash: str
    endorsement_bundle_hash: str
    registry_hash: str
    status: Literal["trusted", "trusted_with_limitations", "conflict", "untrusted"]
    trusted_reference_ids: list[str]
    trusted_endorsement_ids: list[str]
    conflicts: list[str]
    limitations: list[str]
    signer: dict[str, object]
    signature: str

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


def build_reference_values(
    manifest: RuntimeReferenceManifest,
    *,
    issuer_hash: str = "sha256:" + "0" * 64,
) -> ReferenceValueSet:
    components = {
        "artifact": manifest.artifact_digest,
        "model": manifest.model_digest,
        "tools": manifest.tool_bundle_digest,
        "configuration": manifest.configuration_digest,
        "policy": manifest.policy_digest,
        "dependencies": manifest.dependency_manifest_digest,
        "authority": manifest.authority_hash,
    }
    values = [
        ReferenceValue(
            reference_id=make_id("ref", [component, digest, 1]),
            component_type=component,
            digest=digest,
            version=1,
            valid_from=manifest.valid_from,
            valid_until=manifest.valid_until,
            issuer_hash=issuer_hash,
        )
        for component, digest in sorted(components.items())
    ]
    return ReferenceValueSet(
        set_id=make_id("refset", [manifest.runtime_id, components]),
        manifest_hash=hash_obj(manifest.signed_payload()),
        values=values,
    )


def detect_reference_conflicts(
    references: ReferenceValueSet,
    endorsements: EndorsementBundle,
) -> list[str]:
    conflicts: list[str] = []
    active: dict[str, str] = {}
    for value in references.values:
        if value.lifecycle not in {"active", "grace_period", "emergency_replacement"}:
            continue
        prior = active.get(value.component_type)
        if prior is not None and prior != value.digest:
            conflicts.append(f"reference:{value.component_type}")
        active[value.component_type] = value.digest
    endorsement_states: dict[str, Lifecycle] = {}
    for endorsement in endorsements.endorsements:
        prior = endorsement_states.get(endorsement.subject_hash)
        if prior is not None and prior != endorsement.lifecycle:
            conflicts.append(f"endorsement:{endorsement.subject_hash}")
        endorsement_states[endorsement.subject_hash] = endorsement.lifecycle
    return sorted(set(conflicts))


def appraise_references(
    references: ReferenceValueSet,
    endorsements: EndorsementBundle,
    registry: TrustedReferenceRegistry,
    provider: SigningProvider | None = None,
) -> ReferenceAppraisalBundle:
    signer = provider or FixtureProvider()
    conflicts = detect_reference_conflicts(references, endorsements)
    trusted_refs = [
        item.reference_id for item in references.values
        if references.set_id in registry.trusted_set_ids
        and item.reference_id not in registry.revoked_reference_ids
        and item.lifecycle in {"active", "grace_period", "emergency_replacement"}
    ]
    trusted_endorsements = [
        item.endorsement_id for item in endorsements.endorsements
        if item.endorser_hash in registry.trusted_endorser_hashes
        and item.endorsement_id not in registry.revoked_endorsement_ids
        and item.lifecycle in {"active", "grace_period"}
    ]
    limitations: list[str] = []
    if not endorsements.endorsements:
        limitations.append("endorsements_not_supplied")
    if conflicts:
        status: Literal["trusted", "trusted_with_limitations", "conflict", "untrusted"] = "conflict"
    elif len(trusted_refs) != len(references.values):
        status = "untrusted"
    elif limitations or len(trusted_endorsements) != len(endorsements.endorsements):
        status = "trusted_with_limitations"
    else:
        status = "trusted"
    unsigned = ReferenceAppraisalBundle(
        appraisal_id=make_id(
            "refappraisal",
            [references.set_id, endorsements.bundle_id, registry.registry_id],
        ),
        reference_set_hash=hash_obj(references.model_dump(mode="json")),
        endorsement_bundle_hash=hash_obj(endorsements.model_dump(mode="json")),
        registry_hash=hash_obj(registry.model_dump(mode="json")),
        status=status,
        trusted_reference_ids=sorted(trusted_refs),
        trusted_endorsement_ids=sorted(trusted_endorsements),
        conflicts=conflicts,
        limitations=limitations,
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_reference_appraisal(
    appraisal: ReferenceAppraisalBundle,
    provider: SigningProvider,
) -> bool:
    return provider.verify(appraisal.signed_payload(), appraisal.signature)


def export_corim_projection(references: ReferenceValueSet) -> dict[str, object]:
    return {
        "tag-identity": {"id": references.set_id},
        "corim-meta": {"profile": "experimental-codetrials-v4.8"},
        "tags": [
            {
                "reference-id": value.reference_id,
                "measurement-digest": value.digest,
            }
            for value in references.values
        ],
        "experimental": True,
        "limitations": ["projection_only_not_native_trust_source"],
    }


def import_corim_projection(payload: object) -> list[dict[str, str]]:
    if not isinstance(payload, dict):
        return []
    projection = cast("dict[str, object]", payload)
    if projection.get("experimental") is not True:
        return []
    tags = projection.get("tags")
    if not isinstance(tags, list):
        return []
    result: list[dict[str, str]] = []
    for item in cast("list[object]", tags):
        if isinstance(item, dict):
            tag = cast("dict[object, object]", item)
            result.append(
                {
                    "reference_id": str(tag.get("reference-id", "")),
                    "digest": str(tag.get("measurement-digest", "")),
                }
            )
    return result
