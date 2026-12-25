"""Durable backend contracts and configuration adapters."""

from codetrials.transactions.backends.base import (
    BackendExecution,
    DurableBackend,
    WorkflowSubmission,
)
from codetrials.transactions.backends.native import NativeLocalBackend

__all__ = [
    "BackendExecution",
    "DurableBackend",
    "NativeLocalBackend",
    "WorkflowSubmission",
]
