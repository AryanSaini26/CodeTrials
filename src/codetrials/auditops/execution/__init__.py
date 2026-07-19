"""AuditOps controlled execution and provenance."""

from codetrials.auditops.execution.orchestrator import execute_plan
from codetrials.auditops.execution.results import (
    ExecutionProvenance,
    ExecutionRun,
    NormalizedTestResult,
)

__all__ = [
    "ExecutionProvenance",
    "ExecutionRun",
    "NormalizedTestResult",
    "execute_plan",
]
