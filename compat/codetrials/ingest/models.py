"""Normalized models for agent work ingested from outside CodeTrials."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

SourceType = Literal["github-pr", "local-diff", "worktree", "trace", "slack-thread"]


def _empty_data() -> dict[str, str]:
    return {}


@dataclass(frozen=True, slots=True)
class AgentWorkItem:
    """A unit of agent-produced work, normalized across vendors and sources."""

    id: str
    source_type: SourceType
    source_ref: str
    agent_name: str
    created_at: str
    agent_vendor: str | None = None
    requested_by: str | None = None
    repo_path: str | None = None
    base_ref: str | None = None
    head_ref: str | None = None
    diff_path: str | None = None
    trace_path: str | None = None
    prompt_summary: str | None = None
    raw_source_artifact: str | None = None


@dataclass(frozen=True, slots=True)
class AgentActivityEvent:
    """One normalized event in an agent's activity timeline."""

    id: str
    work_item_id: str
    agent_name: str
    type: str
    timestamp: str | None = None
    actor: str | None = None
    message: str | None = None
    tool_name: str | None = None
    command: tuple[str, ...] | None = None
    file_path: str | None = None
    risk_category: str | None = None
    # "observed" = a fact CodeTrials derived itself (e.g. from the diff);
    # "reported" = taken from a vendor-supplied trace/log.
    origin: str = "observed"
    data: dict[str, str] = field(default_factory=_empty_data)
