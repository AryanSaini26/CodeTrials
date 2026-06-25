"""SQLite run history for CodeTrials."""

from codetrials.db.connection import connect_database, initialize_database
from codetrials.db.models import (
    AgentRunRecord,
    FindingRecord,
    RuntimeActionRecord,
    RuntimeDecisionRecord,
    RuntimeSessionRecord,
    RuntimeStagedActionRecord,
    RuntimeTimelineEntry,
    SuiteRunRecord,
)
from codetrials.db.repository import RunRepository

__all__ = [
    "AgentRunRecord",
    "FindingRecord",
    "RunRepository",
    "RuntimeActionRecord",
    "RuntimeDecisionRecord",
    "RuntimeSessionRecord",
    "RuntimeStagedActionRecord",
    "RuntimeTimelineEntry",
    "SuiteRunRecord",
    "connect_database",
    "initialize_database",
]
