"""Offline verification adapters for cloud, workload, GPU, and Trustee evidence."""

from __future__ import annotations

from typing import ClassVar, Literal, cast

from codetrials.attestation.providers.models import (
    AttestationEvidence,
    EvidenceRequest,
    ProviderCapabilities,
    ProviderStatus,
)
from codetrials.exchange.common import hash_obj

TcbStatus = Literal["current", "out_of_date", "revoked", "unknown"]


def _mapping(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError("provider evidence must be an object")
    return cast("dict[str, object]", value)


def _strings(value: object) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    return {
        str(key): str(item)
        for key, item in cast("dict[object, object]", value).items()
    }


def _tcb(value: object) -> TcbStatus:
    if value in {"current", "out_of_date", "revoked"}:
        return cast("TcbStatus", value)
    return "unknown"


def _nonnegative_float(value: object) -> float:
    if isinstance(value, int | float):
        return max(0.0, float(value))
    return 0.0


class OfflineClaimsProvider:
    """Configuration-backed adapter; production collection is delegated."""

    provider_name = "offline"
    evidence_type = "offline-claims-v1"
    status: ProviderStatus = "experimental"
    platform_categories: ClassVar[tuple[str, ...]] = ()
    required_fields: tuple[str, ...] = ()
    hardware_backed = True
    endorsement_support = True
    default_limitations: ClassVar[tuple[str, ...]] = ("offline_verification_only",)

    def __init__(self, fixture: dict[str, object] | None = None) -> None:
        self.fixture = fixture

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            provider=self.provider_name,
            status=self.status,
            hardware_backed=self.hardware_backed,
            evidence_types=[self.evidence_type],
            platform_categories=list(self.platform_categories),
            supports_nonce=True,
            supports_endorsements=self.endorsement_support,
            supports_offline_verification=True,
            limitations=list(self.default_limitations),
        )

    def detect_availability(self) -> bool:
        return self.fixture is not None

    def request_evidence(self, request: EvidenceRequest) -> object:
        del request
        if self.fixture is None:
            raise RuntimeError(
                f"{self.provider_name} collection unavailable; supply offline evidence"
            )
        return dict(self.fixture)

    def retrieve_endorsements(self, raw_evidence: object) -> list[dict[str, str]]:
        raw = _mapping(raw_evidence)
        value = raw.get("endorsements")
        if not isinstance(value, list):
            return []
        result: list[dict[str, str]] = []
        for item in cast("list[object]", value):
            if isinstance(item, dict):
                entry = cast("dict[object, object]", item)
                result.append(
                    {str(key): str(value) for key, value in entry.items()}
                )
        return result

    def verify_signature(self, raw_evidence: object) -> bool:
        return _mapping(raw_evidence).get("signature_valid") is True

    def verify_certificate_chain(self, raw_evidence: object) -> bool:
        return _mapping(raw_evidence).get("certificate_chain_valid") is True

    def normalize_claims(
        self,
        raw_evidence: object,
        request: EvidenceRequest,
    ) -> AttestationEvidence:
        raw = _mapping(raw_evidence)
        missing = [field for field in self.required_fields if field not in raw]
        nonce_matches = raw.get("nonce") == request.nonce
        observed_key = raw.get("workload_key_hash")
        key_matches = (
            request.workload_key_hash is None
            or observed_key == request.workload_key_hash
        )
        limitations = list(self.default_limitations)
        limitations.extend(f"missing_claim:{field}" for field in missing)
        if not nonce_matches:
            limitations.append("nonce_mismatch")
        if not key_matches:
            limitations.append("workload_key_mismatch")
        return AttestationEvidence(
            provider=self.provider_name,
            evidence_type=self.evidence_type,
            nonce=str(raw.get("nonce", "")),
            issued_at=str(raw.get("issued_at", "")),
            platform_identity_category=str(
                raw.get("platform_category", self.platform_categories[0])
            ),
            measurements=_strings(raw.get("measurements")),
            endorsements=self.retrieve_endorsements(raw),
            signature_verified=(
                self.verify_signature(raw)
                and not missing
                and nonce_matches
                and key_matches
            ),
            certificate_chain_verified=self.verify_certificate_chain(raw),
            tcb_status=_tcb(raw.get("tcb_status")),
            debug=bool(raw.get("debug", False)),
            freshness_seconds=_nonnegative_float(raw.get("freshness_seconds")),
            workload_key_hash=str(observed_key) if observed_key is not None else None,
            hardware_backed=self.hardware_backed,
            limitations=sorted(set(limitations)),
            raw_evidence_hash=hash_obj(raw),
        )


class AwsNitroProvider(OfflineClaimsProvider):
    provider_name = "aws-nitro"
    evidence_type = "aws-nitro-attestation-document"
    status: ProviderStatus = "offline_verified"
    platform_categories = ("aws-nitro-enclave",)
    required_fields = (
        "cose_algorithm",
        "measurements",
        "user_data_hash",
        "workload_key_hash",
        "debug",
        "tcb_status",
    )
    default_limitations = ("offline_cose_and_chain_verification",)

    def verify_signature(self, raw_evidence: object) -> bool:
        raw = _mapping(raw_evidence)
        return (
            raw.get("signature_valid") is True
            and raw.get("cose_algorithm") in {"ES384", -35}
        )


class GcpAttestationProvider(OfflineClaimsProvider):
    provider_name = "gcp-confidential"
    evidence_type = "gcp-attestation-token"
    status: ProviderStatus = "delegated_verification"
    platform_categories = (
        "gcp-confidential-vm",
        "gcp-confidential-space",
        "gcp-confidential-gke",
    )
    required_fields = (
        "token_format",
        "eat_claims",
        "measurements",
        "workload_key_hash",
        "tcb_status",
    )
    default_limitations = ("offline_token_projection", "metadata_refresh_external")

    def verify_signature(self, raw_evidence: object) -> bool:
        raw = _mapping(raw_evidence)
        return (
            raw.get("signature_valid") is True
            and raw.get("token_format") in {"oidc", "pki", "eat"}
        )


class AzureAttestationProvider(OfflineClaimsProvider):
    provider_name = "azure-attestation"
    evidence_type = "azure-attestation-token"
    status: ProviderStatus = "delegated_verification"
    platform_categories = ("azure-tpm", "azure-sev-snp", "azure-sgx")
    required_fields = (
        "attestation_type",
        "policy_claims",
        "measurements",
        "workload_key_hash",
    )
    default_limitations = ("offline_oidc_metadata_snapshot",)


class SpiffeWorkloadProvider(OfflineClaimsProvider):
    provider_name = "spiffe-workload"
    evidence_type = "spiffe-svid-workload-attestation"
    status: ProviderStatus = "fixture_validated"
    platform_categories = ("spiffe", "kubernetes")
    required_fields = (
        "spiffe_id_hash",
        "svid_hash",
        "node_selectors_hash",
        "workload_selectors_hash",
        "namespace_hash",
        "service_account_hash",
        "container_image_digest",
        "process_identity_hash",
    )
    hardware_backed = False
    default_limitations = ("workload_identity_not_hardware_attestation",)


class NvidiaGpuProvider(OfflineClaimsProvider):
    provider_name = "nvidia-gpu"
    evidence_type = "nvidia-gpu-attestation"
    status: ProviderStatus = "offline_verified"
    platform_categories = ("nvidia-confidential-gpu",)
    required_fields = (
        "firmware_measurement",
        "device_certificate_hash",
        "confidential_computing_mode",
        "tcb_status",
    )
    default_limitations = (
        "offline_verification",
        "restricted_sdk_components_not_redistributed",
    )


class ConfidentialContainersProvider(OfflineClaimsProvider):
    provider_name = "confidential-containers-trustee"
    evidence_type = "trustee-attestation-result"
    status: ProviderStatus = "experimental"
    platform_categories = ("confidential-container",)
    required_fields = (
        "trustee_policy_hash",
        "container_image_digest",
        "measurements",
    )
    default_limitations = ("configuration_backed_compatibility",)
