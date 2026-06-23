"""Repository-native verification execution."""

from codetrials.verify.baseline import BaselineEvaluation, evaluate_baseline
from codetrials.verify.engine import (
    VerificationEngine,
    VerificationResult,
    redact_hidden_output,
)
from codetrials.verify.reference import ReferenceEvaluation, evaluate_reference

__all__ = [
    "BaselineEvaluation",
    "ReferenceEvaluation",
    "VerificationEngine",
    "VerificationResult",
    "evaluate_baseline",
    "evaluate_reference",
    "redact_hidden_output",
]

