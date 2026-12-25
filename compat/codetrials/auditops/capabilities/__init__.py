"""AuditOps capability scoping and applicability."""

from codetrials.auditops.capabilities.applicability import (
    ApplicabilityReport,
    ControlApplicability,
    evaluate_applicability,
)
from codetrials.auditops.capabilities.model import (
    CapabilityScope,
    ScopeAssessment,
    ScopeIssue,
    assess_scope,
    load_capability_scope,
    signed_scope_record,
)

__all__ = [
    "ApplicabilityReport",
    "CapabilityScope",
    "ControlApplicability",
    "ScopeAssessment",
    "ScopeIssue",
    "assess_scope",
    "evaluate_applicability",
    "load_capability_scope",
    "signed_scope_record",
]
