"""Multi-agent transaction delegation, joins, conflicts, and receipts."""

from codetrials.transactions.multiagent.conflicts import detect_conflicts
from codetrials.transactions.multiagent.delegation import (
    TransactionDelegationRecord,
    create_delegation,
    validate_narrowed_authority,
)
from codetrials.transactions.multiagent.joins import JoinPolicy, evaluate_join
from codetrials.transactions.multiagent.receipts import (
    CombinedTransactionReceipt,
    build_combined_receipt,
    verify_combined_receipt,
)
from codetrials.transactions.multiagent.subtransactions import (
    SubTransaction,
    SubTransactionResult,
)

__all__ = [
    "CombinedTransactionReceipt",
    "JoinPolicy",
    "SubTransaction",
    "SubTransactionResult",
    "TransactionDelegationRecord",
    "build_combined_receipt",
    "create_delegation",
    "detect_conflicts",
    "evaluate_join",
    "validate_narrowed_authority",
    "verify_combined_receipt",
]
