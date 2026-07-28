"""Optional transaction protocol and participant adapters."""

from codetrials.transactions.protocols.a2a import A2ATransactionExtension
from codetrials.transactions.protocols.http import HttpParticipantAdapter, HttpParticipantConfig
from codetrials.transactions.protocols.mcp import (
    McpTransactionExtension,
    McpTransactionTask,
)

__all__ = [
    "A2ATransactionExtension",
    "HttpParticipantAdapter",
    "HttpParticipantConfig",
    "McpTransactionExtension",
    "McpTransactionTask",
]
