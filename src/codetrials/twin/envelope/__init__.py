"""Verified Operational Envelope v1 construction and verification."""

from codetrials.twin.envelope.builder import (
    OperationalEnvelopeBuildRequest,
    build_operational_envelope,
)
from codetrials.twin.envelope.lifecycle import (
    EnvelopeBindingContext,
    envelope_invalidation_reasons,
)
from codetrials.twin.envelope.schema import (
    OperationalEnvelope,
    VerificationBackendBinding,
)
from codetrials.twin.envelope.verification import (
    EnvelopeVerification,
    verify_operational_envelope,
)

__all__ = [
    "EnvelopeBindingContext",
    "EnvelopeVerification",
    "OperationalEnvelope",
    "OperationalEnvelopeBuildRequest",
    "VerificationBackendBinding",
    "build_operational_envelope",
    "envelope_invalidation_reasons",
    "verify_operational_envelope",
]
