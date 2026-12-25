"""Verifiable Agent Runtime + Attested Execution Receipts (v4.8).

This package composes CodeTrials' existing Passport, Action Permit, Gateway,
Signals, signing, privacy, and evidence systems.  It does not create a new
identity standard, policy engine, replay ledger, or cryptographic primitive.
"""

from codetrials.attestation.boundaries import (
    ATTESTATION_BOUNDARY,
    AttestationFeatureMapping,
    evaluate_attestation_feature_mapping,
)

__all__ = [
    "ATTESTATION_BOUNDARY",
    "AttestationFeatureMapping",
    "evaluate_attestation_feature_mapping",
]
