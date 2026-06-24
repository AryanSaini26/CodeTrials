"""Ingestion layer for agent work produced outside CodeTrials."""

from codetrials.ingest.detect import detect_agent_from_signals, detect_vendor
from codetrials.ingest.models import AgentActivityEvent, AgentWorkItem, SourceType
from codetrials.ingest.normalize import normalize_activity
from codetrials.ingest.sources import (
    ingest_local_diff,
    ingest_trace,
    ingest_worktree,
)
from codetrials.ingest.store import IngestStore

__all__ = [
    "AgentActivityEvent",
    "AgentWorkItem",
    "IngestStore",
    "SourceType",
    "detect_agent_from_signals",
    "detect_vendor",
    "ingest_local_diff",
    "ingest_trace",
    "ingest_worktree",
    "normalize_activity",
]
