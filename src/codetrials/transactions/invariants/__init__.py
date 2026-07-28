"""Transaction invariants, budget enforcement, and irreversible gates."""

from codetrials.transactions.invariants.approval import (
    TransactionApproval,
    issue_approval,
    verify_approval,
)
from codetrials.transactions.invariants.compiler import compile_invariants
from codetrials.transactions.invariants.evaluator import (
    InvariantContext,
    InvariantEvaluation,
    evaluate_invariants,
)
from codetrials.transactions.invariants.irreversible import gate_irreversible_step
from codetrials.transactions.invariants.schema import TransactionInvariant

__all__ = [
    "InvariantContext",
    "InvariantEvaluation",
    "TransactionApproval",
    "TransactionInvariant",
    "compile_invariants",
    "evaluate_invariants",
    "gate_irreversible_step",
    "issue_approval",
    "verify_approval",
]
