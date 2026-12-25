"""Attested runtime admission and protected-surface enforcement."""

from codetrials.attestation.integrations.runtime import (
    AttestedAdmissionArtifacts,
    AttestedEnforcementResult,
    RuntimeBindings,
    admit_attested_runtime,
    enforce_a2a_attested_task,
    enforce_attested_runner,
    enforce_attested_surface,
    enforce_http_sidecar,
    enforce_mcp_attested_tool,
)

__all__ = [
    "AttestedAdmissionArtifacts",
    "AttestedEnforcementResult",
    "RuntimeBindings",
    "admit_attested_runtime",
    "enforce_a2a_attested_task",
    "enforce_attested_runner",
    "enforce_attested_surface",
    "enforce_http_sidecar",
    "enforce_mcp_attested_tool",
]
