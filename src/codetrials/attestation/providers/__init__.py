"""Provider-neutral runtime-attestation evidence collection."""

from codetrials.attestation.providers.builtin import (
    DeterministicFixtureProvider,
    SoftwareEmulatedProvider,
    TpmQuoteProvider,
    provider_compatibility,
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
    "DeterministicFixtureProvider",
    "EvidenceRequest",
    "ProviderCapabilities",
    "SoftwareEmulatedProvider",
    "TpmQuoteProvider",
    "provider_compatibility",
]
