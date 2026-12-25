"""Attested workload identity issuance, rotation, and revocation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from codetrials.attestation.appraisal import RuntimeAttestationResult
from codetrials.attestation.manifests import (
    RuntimeReferenceManifest,
    verify_runtime_manifest,
)
from codetrials.exchange.common import hash_obj, make_id
from codetrials.exchange.signing import (
    FixtureProvider,
    SigningProvider,
    generate_dev_keypair,
)


@dataclass(slots=True)
class EphemeralWorkloadKey:
    """In-memory workload key; private bytes are never serializable."""

    private_seed: bytearray = field(repr=False)
    public_key: bytes
    boundary: str = "workload_memory"

    @property
    def public_key_hex(self) -> str:
        return self.public_key.hex()

    @property
    def public_key_hash(self) -> str:
        return "sha256:" + hash_obj(self.public_key_hex).removeprefix("sha256:")

    def destroy(self) -> None:
        for index in range(len(self.private_seed)):
            self.private_seed[index] = 0


class AttestedWorkloadIdentity(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["4.8"] = "4.8"
    identity_id: str
    deployment_id_hash: str
    agent_identity_hash: str
    runtime_id: str
    runtime_manifest_hash: str
    attestation_result_hash: str
    passport_hash: str
    agent_card_hash: str
    authority_hash: str
    workload_public_key_hex: str
    workload_public_key_hash: str
    spiffe_id_hash: str | None = None
    valid_from: str
    valid_until: str
    audience: list[str]
    rotation: int = Field(default=0, ge=0)
    supersedes_identity_id: str | None = None
    signer: dict[str, object]
    signature: str
    privacy: str = "source-free identity binding; public key and content hashes only"

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


class IdentityVerification(BaseModel):
    model_config = ConfigDict(extra="forbid")
    valid: bool
    status: Literal["active", "suspended", "revoked", "invalid"]
    reasons: list[str]
    identity_hash: str


class IdentityRegistry:
    """Local status and anti-reuse registry; no automatic trust expansion."""

    def __init__(self) -> None:
        self._bindings: dict[str, tuple[str, str, str]] = {}
        self._statuses: dict[str, Literal["active", "suspended", "revoked"]] = {}

    def register(self, identity: AttestedWorkloadIdentity) -> None:
        binding = (
            identity.deployment_id_hash,
            identity.agent_identity_hash,
            identity.runtime_manifest_hash,
        )
        existing = self._bindings.get(identity.workload_public_key_hash)
        if existing is not None and existing != binding:
            raise ValueError("workload key reuse across identity binding is prohibited")
        self._bindings[identity.workload_public_key_hash] = binding
        self._statuses[identity.identity_id] = "active"

    def suspend(self, identity_id: str) -> None:
        if self._statuses.get(identity_id) != "revoked":
            self._statuses[identity_id] = "suspended"

    def revoke(self, identity_id: str) -> None:
        self._statuses[identity_id] = "revoked"

    def status(
        self,
        identity_id: str,
    ) -> Literal["active", "suspended", "revoked", "invalid"]:
        return self._statuses.get(identity_id, "invalid")


def generate_ephemeral_workload_key(seed: bytes | None = None) -> EphemeralWorkloadKey:
    private, public = generate_dev_keypair(seed)
    return EphemeralWorkloadKey(private_seed=bytearray(private), public_key=public)


def issue_workload_identity(
    result: RuntimeAttestationResult,
    manifest: RuntimeReferenceManifest,
    workload_key: EphemeralWorkloadKey,
    *,
    deployment_id_hash: str,
    audience: list[str],
    valid_from: str,
    valid_until: str,
    spiffe_id_hash: str | None = None,
    provider: SigningProvider | None = None,
    attestation_verifier: SigningProvider | None = None,
    manifest_verifier: SigningProvider | None = None,
    registry: IdentityRegistry | None = None,
    rotation: int = 0,
    supersedes_identity_id: str | None = None,
) -> AttestedWorkloadIdentity:
    signer = provider or FixtureProvider()
    verifier = attestation_verifier or signer
    runtime_verifier = manifest_verifier or signer
    if result.status != "verified":
        raise ValueError("workload identity requires a verified attestation result")
    if not verifier.verify(result.signed_payload(), result.signature):
        raise ValueError("workload identity requires a signature-valid attestation result")
    if not verify_runtime_manifest(manifest, runtime_verifier):
        raise ValueError("workload identity requires a signature-valid runtime manifest")
    if not audience:
        raise ValueError("workload identity requires at least one audience")
    manifest_hash = hash_obj(manifest.signed_payload())
    unsigned = AttestedWorkloadIdentity(
        identity_id=make_id(
            "workload-identity",
            [
                deployment_id_hash,
                manifest.runtime_id,
                result.result_id,
                workload_key.public_key_hash,
                rotation,
            ],
        ),
        deployment_id_hash=deployment_id_hash,
        agent_identity_hash=manifest.agent_identity_hash,
        runtime_id=manifest.runtime_id,
        runtime_manifest_hash=manifest_hash,
        attestation_result_hash=hash_obj(result.signed_payload()),
        passport_hash=manifest.passport_hash,
        agent_card_hash=manifest.agent_card_hash,
        authority_hash=manifest.authority_hash,
        workload_public_key_hex=workload_key.public_key_hex,
        workload_public_key_hash=workload_key.public_key_hash,
        spiffe_id_hash=spiffe_id_hash,
        valid_from=valid_from,
        valid_until=valid_until,
        audience=sorted(set(audience)),
        rotation=rotation,
        supersedes_identity_id=supersedes_identity_id,
        signer=signer.public_material(),
        signature="pending",
    )
    identity = unsigned.model_copy(
        update={"signature": signer.sign(unsigned.signed_payload())}
    )
    if registry is not None:
        registry.register(identity)
    return identity


def rotate_workload_identity(
    current: AttestedWorkloadIdentity,
    result: RuntimeAttestationResult,
    manifest: RuntimeReferenceManifest,
    new_key: EphemeralWorkloadKey,
    *,
    provider: SigningProvider,
    registry: IdentityRegistry,
) -> AttestedWorkloadIdentity:
    registry.revoke(current.identity_id)
    return issue_workload_identity(
        result,
        manifest,
        new_key,
        deployment_id_hash=current.deployment_id_hash,
        audience=current.audience,
        valid_from=current.valid_from,
        valid_until=current.valid_until,
        spiffe_id_hash=current.spiffe_id_hash,
        provider=provider,
        attestation_verifier=provider,
        manifest_verifier=provider,
        registry=registry,
        rotation=current.rotation + 1,
        supersedes_identity_id=current.identity_id,
    )


def verify_workload_identity(
    identity: AttestedWorkloadIdentity,
    provider: SigningProvider,
    registry: IdentityRegistry,
    *,
    now: str,
    audience: str,
    deployment_id_hash: str,
    agent_identity_hash: str,
    runtime_manifest_hash: str,
) -> IdentityVerification:
    reasons: list[str] = []
    if not provider.verify(identity.signed_payload(), identity.signature):
        reasons.append("identity_signature_invalid")
    if not (identity.valid_from <= now < identity.valid_until):
        reasons.append("identity_outside_validity")
    if audience not in identity.audience:
        reasons.append("identity_audience_mismatch")
    if identity.deployment_id_hash != deployment_id_hash:
        reasons.append("identity_deployment_mismatch")
    if identity.agent_identity_hash != agent_identity_hash:
        reasons.append("identity_agent_mismatch")
    if identity.runtime_manifest_hash != runtime_manifest_hash:
        reasons.append("identity_manifest_mismatch")
    registry_status = registry.status(identity.identity_id)
    if registry_status != "active":
        reasons.append(f"identity_{registry_status}")
    status: Literal["active", "suspended", "revoked", "invalid"]
    status = registry_status if not reasons else (
        registry_status if registry_status in {"suspended", "revoked"} else "invalid"
    )
    return IdentityVerification(
        valid=not reasons,
        status=status,
        reasons=reasons,
        identity_hash=hash_obj(identity.model_dump(mode="json")),
    )
