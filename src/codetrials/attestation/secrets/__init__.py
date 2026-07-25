"""Attestation-gated secret release and source-free receipts."""

from codetrials.attestation.secrets.models import (
    FixtureSecretStore,
    SealedConfigurationBundle,
    SecretLease,
    SecretReleaseBroker,
    SecretReleaseOutcome,
    SecretReleasePolicy,
    SecretReleaseReceipt,
    SecretStoreAdapter,
    build_sealed_configuration,
    verify_secret_release_receipt,
)

__all__ = [
    "FixtureSecretStore",
    "SealedConfigurationBundle",
    "SecretLease",
    "SecretReleaseBroker",
    "SecretReleaseOutcome",
    "SecretReleasePolicy",
    "SecretReleaseReceipt",
    "SecretStoreAdapter",
    "build_sealed_configuration",
    "verify_secret_release_receipt",
]
