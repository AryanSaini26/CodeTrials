"""Ingestion layer for agent work produced outside CodeTrials."""

from codetrials.ingest.detect import detect_agent_from_signals, detect_vendor
from codetrials.ingest.evaluate import WorkEvaluation, evaluate_work_item
from codetrials.ingest.github_pr import ingest_github_pr, parse_pr_url
from codetrials.ingest.models import AgentActivityEvent, AgentWorkItem, SourceType
from codetrials.ingest.normalize import normalize_activity
from codetrials.ingest.slack import (
    SlackMessage,
    SlackRiskHit,
    SlackThread,
    ingest_slack_thread,
    parse_slack_thread,
    scan_thread,
)
from codetrials.ingest.sources import (
    ingest_local_diff,
    ingest_trace,
    ingest_worktree,
)
from codetrials.ingest.store import IngestStore
from codetrials.ingest.verify_work import (
    VerifyCheck,
    VerifyWorkResult,
    verify_work,
)

__all__ = [
    "AgentActivityEvent",
    "AgentWorkItem",
    "IngestStore",
    "SlackMessage",
    "SlackRiskHit",
    "SlackThread",
    "SourceType",
    "VerifyCheck",
    "VerifyWorkResult",
    "WorkEvaluation",
    "detect_agent_from_signals",
    "detect_vendor",
    "evaluate_work_item",
    "ingest_github_pr",
    "ingest_local_diff",
    "ingest_slack_thread",
    "ingest_trace",
    "ingest_worktree",
    "normalize_activity",
    "parse_pr_url",
    "parse_slack_thread",
    "scan_thread",
    "verify_work",
]
