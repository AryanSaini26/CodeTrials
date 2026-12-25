"""Verifiable agent transactions and durable commit/compensation semantics.

The package coordinates existing CodeTrials authority, permits, runtime staging, signing, replay,
Signals, and incident evidence. External mutation remains disabled by default.
"""

from codetrials.transactions.models import (
    StepState,
    TransactionProfile,
    TransactionState,
    transition_step,
    transition_transaction,
)
from codetrials.transactions.storage import TransactionWorkspace

__all__ = [
    "StepState",
    "TransactionProfile",
    "TransactionState",
    "TransactionWorkspace",
    "transition_step",
    "transition_transaction",
]
