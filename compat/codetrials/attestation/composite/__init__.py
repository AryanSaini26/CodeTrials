"""Composite runtime evidence and weakest-link appraisal."""

from codetrials.attestation.composite.models import (
    ComponentEvidence,
    ComponentOutcome,
    CompositeAttestationResult,
    CompositeCompletenessPolicy,
    CompositeRuntimeEvidence,
    build_composite_evidence,
    evaluate_composite,
    verify_composite_result,
)

__all__ = [
    "ComponentEvidence",
    "ComponentOutcome",
    "CompositeAttestationResult",
    "CompositeCompletenessPolicy",
    "CompositeRuntimeEvidence",
    "build_composite_evidence",
    "evaluate_composite",
    "verify_composite_result",
]
