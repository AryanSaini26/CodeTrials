"""Provider-neutral runtime evidence contracts."""

from __future__ import annotations

from typing import Literal, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field

ProviderStatus = Literal[
    "native",
    "offline_verified",
    "fixture_validated",
    "experimental",
    "delegated_verification",
    "unsupported",
]


class EvidenceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nonce: str = Field(min_length=16)
    workload_key_hash: str | None = None
    expected_measurements: dict[str, str] = Field(default_factory=dict)
    maximum_age_seconds: int = Field(default=300, ge=1)


class ProviderCapabilities(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: str
    status: ProviderStatus
    hardware_backed: bool
    evidence_types: list[str]
    platform_categories: list[str]
    supports_nonce: bool
    supports_endorsements: bool
    supports_offline_verification: bool
    limitations: list[str] = Field(default_factory=list)


class AttestationEvidence(BaseModel):
    """Normalized, source-free claims produced by every provider."""

    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["4.8"] = "4.8"
    provider: str
    evidence_type: str
    nonce: str
    issued_at: str
    platform_identity_category: str
    measurements: dict[str, str]
    endorsements: list[dict[str, str]] = Field(
        default_factory=lambda: [],
    )
    signature_verified: bool
    certificate_chain_verified: bool
    tcb_status: Literal["current", "out_of_date", "revoked", "unknown"]
    debug: bool
    freshness_seconds: float = Field(ge=0)
    workload_key_hash: str | None = None
    hardware_backed: bool
    limitations: list[str] = Field(default_factory=list)
    raw_evidence_hash: str
    privacy: str = "normalized claims only; raw evidence and private identifiers excluded"


@runtime_checkable
class AttestationEvidenceProvider(Protocol):
    """Collection and verification seam implemented by runtime providers."""

    def capabilities(self) -> ProviderCapabilities: ...

    def detect_availability(self) -> bool: ...

    def request_evidence(self, request: EvidenceRequest) -> object: ...

    def retrieve_endorsements(self, raw_evidence: object) -> list[dict[str, str]]: ...

    def verify_signature(self, raw_evidence: object) -> bool: ...

    def verify_certificate_chain(self, raw_evidence: object) -> bool: ...

    def normalize_claims(
        self,
        raw_evidence: object,
        request: EvidenceRequest,
    ) -> AttestationEvidence: ...
