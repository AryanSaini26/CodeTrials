"""Dry-run-first secret release bound to attested workload identities."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field

from codetrials.attestation.appraisal import RuntimeAttestationResult
from codetrials.attestation.identity import (
    AttestedWorkloadIdentity,
    IdentityRegistry,
    verify_workload_identity,
)
from codetrials.exchange.common import hash_obj, make_id
from codetrials.exchange.signing import FixtureProvider, SigningProvider


class SecretReleasePolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["1"] = "1"
    policy_id: str
    secret_category: str
    required_runtime_policy_hash: str
    required_manifest_hash: str
    require_workload_identity: Literal[True] = True
    maximum_attestation_age_seconds: int = Field(default=300, ge=1)
    allowed_audiences: list[str]
    maximum_lease_seconds: int = Field(default=300, ge=1)
    rotation_required: bool = True
    revocation_behavior: Literal["deny_future_release", "terminate_lease"] = (
        "deny_future_release"
    )


class SealedConfigurationBundle(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["4.8"] = "4.8"
    bundle_id: str
    configuration_hash: str
    sealed_payload_hash: str
    workload_public_key_hash: str
    secret_reference_hashes: list[str]
    algorithm: str = "delegated_to_configured_secret_provider"
    privacy: str = "hashes and key binding only; sealed payload and secrets excluded"


class SecretLease(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lease_id: str
    identity_id: str
    secret_reference_hash: str
    issued_at: str
    expires_at: str
    maximum_lease_seconds: int
    status: Literal["dry_run", "active", "denied", "revoked"]


class SecretReleaseReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["4.8"] = "4.8"
    receipt_id: str
    decision: Literal["dry_run_allowed", "released", "denied"]
    policy_hash: str
    identity_hash: str
    attestation_result_hash: str
    secret_category: str
    secret_reference_hash: str
    lease: SecretLease
    reasons: list[str]
    signer: dict[str, object]
    signature: str
    privacy: str = "secret values are never included; reference hash and decision only"

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


@runtime_checkable
class SecretStoreAdapter(Protocol):
    def provider_name(self) -> str: ...

    def available(self) -> bool: ...

    def read_for_workload(self, secret_reference: str) -> bytes: ...


@dataclass(slots=True)
class FixtureSecretStore:
    """Private fixture store; values never enter public models or logs."""

    values: dict[str, bytes] = field(repr=False)

    def provider_name(self) -> str:
        return "fixture-secret-store"

    def available(self) -> bool:
        return True

    def read_for_workload(self, secret_reference: str) -> bytes:
        try:
            return self.values[secret_reference]
        except KeyError as exc:
            raise ValueError("secret reference not found") from exc


@dataclass(slots=True)
class SecretReleaseOutcome:
    receipt: SecretReleaseReceipt
    secret_value: bytes | None = field(default=None, repr=False)


class SecretReleaseBroker:
    def __init__(
        self,
        store: SecretStoreAdapter,
        *,
        signer: SigningProvider | None = None,
        allow_real_release: bool = False,
    ) -> None:
        self.store = store
        self.signer = signer or FixtureProvider()
        self.allow_real_release = allow_real_release
        self._revoked_identities: set[str] = set()
        self._revoked_results: set[str] = set()

    def revoke_after_drift(
        self,
        *,
        identity_id: str,
        attestation_result_hash: str,
    ) -> None:
        self._revoked_identities.add(identity_id)
        self._revoked_results.add(attestation_result_hash)

    def release(
        self,
        secret_reference: str,
        identity: AttestedWorkloadIdentity,
        result: RuntimeAttestationResult,
        policy: SecretReleasePolicy,
        identity_registry: IdentityRegistry,
        identity_verifier: SigningProvider,
        *,
        now: str,
        lease_expires_at: str,
        dry_run: bool = True,
        confirm_real_release: bool = False,
    ) -> SecretReleaseOutcome:
        reasons: list[str] = []
        identity_hash = hash_obj(identity.model_dump(mode="json"))
        result_hash = hash_obj(result.model_dump(mode="json"))
        if identity.identity_id in self._revoked_identities:
            reasons.append("identity_revoked_after_drift")
        if result_hash in self._revoked_results:
            reasons.append("attestation_revoked_after_drift")
        verification = verify_workload_identity(
            identity,
            identity_verifier,
            identity_registry,
            now=now,
            audience=(
                policy.allowed_audiences[0]
                if policy.allowed_audiences
                else "missing-audience"
            ),
            deployment_id_hash=identity.deployment_id_hash,
            agent_identity_hash=identity.agent_identity_hash,
            runtime_manifest_hash=identity.runtime_manifest_hash,
        )
        reasons.extend(verification.reasons)
        if not set(identity.audience).intersection(policy.allowed_audiences):
            reasons.append("secret_audience_not_allowed")
        if result.status != "verified":
            reasons.append("attestation_result_not_verified")
        if result.policy_hash != policy.required_runtime_policy_hash:
            reasons.append("runtime_policy_mismatch")
        if identity.runtime_manifest_hash != policy.required_manifest_hash:
            reasons.append("runtime_manifest_mismatch")
        if not self.store.available():
            reasons.append("secret_provider_unavailable")
        if _duration_seconds(now, lease_expires_at) > policy.maximum_lease_seconds:
            reasons.append("secret_lease_exceeds_policy")
        if not dry_run and not (self.allow_real_release and confirm_real_release):
            reasons.append("real_release_requires_configuration_and_confirmation")
        decision: Literal["dry_run_allowed", "released", "denied"]
        if reasons:
            decision = "denied"
        elif dry_run:
            decision = "dry_run_allowed"
        else:
            decision = "released"
        reference_hash = hash_obj({"secret_reference": secret_reference})
        lease = SecretLease(
            lease_id=make_id(
                "secret-lease",
                [identity.identity_id, reference_hash, now, lease_expires_at],
            ),
            identity_id=identity.identity_id,
            secret_reference_hash=reference_hash,
            issued_at=now,
            expires_at=lease_expires_at,
            maximum_lease_seconds=policy.maximum_lease_seconds,
            status=(
                "denied"
                if decision == "denied"
                else ("dry_run" if dry_run else "active")
            ),
        )
        unsigned = SecretReleaseReceipt(
            receipt_id=make_id("secret-release", [lease.lease_id, decision]),
            decision=decision,
            policy_hash=hash_obj(policy.model_dump(mode="json")),
            identity_hash=identity_hash,
            attestation_result_hash=result_hash,
            secret_category=policy.secret_category,
            secret_reference_hash=reference_hash,
            lease=lease,
            reasons=sorted(set(reasons)),
            signer=self.signer.public_material(),
            signature="pending",
        )
        receipt = unsigned.model_copy(
            update={"signature": self.signer.sign(unsigned.signed_payload())}
        )
        value = (
            self.store.read_for_workload(secret_reference)
            if decision == "released"
            else None
        )
        return SecretReleaseOutcome(receipt=receipt, secret_value=value)


def build_sealed_configuration(
    configuration: dict[str, object],
    *,
    sealed_payload_hash: str,
    workload_public_key_hash: str,
    secret_references: list[str],
) -> SealedConfigurationBundle:
    return SealedConfigurationBundle(
        bundle_id=make_id(
            "sealed-config",
            [
                hash_obj(configuration),
                sealed_payload_hash,
                workload_public_key_hash,
            ],
        ),
        configuration_hash=hash_obj(configuration),
        sealed_payload_hash=sealed_payload_hash,
        workload_public_key_hash=workload_public_key_hash,
        secret_reference_hashes=sorted(
            hash_obj({"secret_reference": item}) for item in secret_references
        ),
    )


def verify_secret_release_receipt(
    receipt: SecretReleaseReceipt,
    provider: SigningProvider,
) -> bool:
    return provider.verify(receipt.signed_payload(), receipt.signature)


def _duration_seconds(start: str, end: str) -> float:
    try:
        start_at = datetime.fromisoformat(start.replace("Z", "+00:00"))
        end_at = datetime.fromisoformat(end.replace("Z", "+00:00"))
    except ValueError:
        return float("inf")
    duration = (end_at - start_at).total_seconds()
    return duration if duration >= 0 else float("inf")
