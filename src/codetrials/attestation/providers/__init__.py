"""Provider-neutral runtime-attestation evidence collection."""

from codetrials.attestation.providers.builtin import (
    DeterministicFixtureProvider,
    SoftwareEmulatedProvider,
    TpmQuoteProvider,
    provider_compatibility,
)
from codetrials.attestation.providers.cloud import (
    AwsNitroProvider,
    AzureAttestationProvider,
    ConfidentialContainersProvider,
    GcpAttestationProvider,
    NvidiaGpuProvider,
    OfflineClaimsProvider,
    SpiffeWorkloadProvider,
)
from codetrials.attestation.providers.models import (
    AttestationEvidence,
    AttestationEvidenceProvider,
    EvidenceRequest,
    ProviderCapabilities,
)

__all__ = [
    "AttestationEvidence",
    "AttestationEvidenceProvider",
    "AwsNitroProvider",
    "AzureAttestationProvider",
    "ConfidentialContainersProvider",
    "DeterministicFixtureProvider",
    "EvidenceRequest",
    "GcpAttestationProvider",
    "NvidiaGpuProvider",
    "OfflineClaimsProvider",
    "ProviderCapabilities",
    "SoftwareEmulatedProvider",
    "SpiffeWorkloadProvider",
    "TpmQuoteProvider",
    "provider_compatibility",
]
