"""Attested, deployment-scoped workload identities."""

from codetrials.attestation.identity.models import (
    AttestedWorkloadIdentity,
    EphemeralWorkloadKey,
    IdentityRegistry,
    IdentityVerification,
    generate_ephemeral_workload_key,
    issue_workload_identity,
    rotate_workload_identity,
    verify_workload_identity,
)

__all__ = [
    "AttestedWorkloadIdentity",
    "EphemeralWorkloadKey",
    "IdentityRegistry",
    "IdentityVerification",
    "generate_ephemeral_workload_key",
    "issue_workload_identity",
    "rotate_workload_identity",
    "verify_workload_identity",
]
