"""Ingest agent work from local diffs, worktrees, and trace logs."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from pathlib import Path

from codetrials.git.repo import GitError, run_git
from codetrials.ingest.detect import detect_vendor
from codetrials.ingest.models import AgentWorkItem
from codetrials.ingest.store import IngestStore


def _work_item_id(source_type: str) -> str:
    return f"work-{source_type.replace('-', '')[:8]}-{uuid.uuid4().hex[:8]}"


def _now() -> str:
    return datetime.now(UTC).isoformat()


def ingest_local_diff(
    store: IngestStore,
    *,
    diff_path: Path,
    agent_name: str,
    repo_path: Path | None = None,
    base_ref: str | None = None,
    prompt_summary: str | None = None,
) -> AgentWorkItem:
    """Ingest a unified diff produced by an external agent."""
    if not diff_path.is_file():
        raise ValueError(f"diff file not found: {diff_path}")
    diff_text = diff_path.read_text(encoding="utf-8", errors="replace")
    work_item = AgentWorkItem(
        id=_work_item_id("local-diff"),
        source_type="local-diff",
        source_ref=str(diff_path),
        agent_name=agent_name,
        agent_vendor=detect_vendor(agent_name),
        created_at=_now(),
        repo_path=str(repo_path) if repo_path else None,
        base_ref=base_ref,
        prompt_summary=prompt_summary,
    )
    return store.save(work_item, diff_text=diff_text)


def ingest_worktree(
    store: IngestStore,
    *,
    path: Path,
    agent_name: str,
    base_ref: str = "HEAD",
) -> AgentWorkItem:
    """Ingest the uncommitted changes in an agent's worktree."""
    if not (path / ".git").exists() and not (path.parent / ".git").exists():
        # Allow detached worktrees whose .git is a file; only require it resolves.
        try:
            run_git(path, "rev-parse", "--is-inside-work-tree")
        except GitError as error:
            raise ValueError(f"{path} is not a Git worktree: {error}") from error
    try:
        result = run_git(path, "diff", base_ref)
    except GitError as error:
        raise ValueError(f"cannot diff worktree at {path}: {error}") from error
    work_item = AgentWorkItem(
        id=_work_item_id("worktree"),
        source_type="worktree",
        source_ref=str(path),
        agent_name=agent_name,
        agent_vendor=detect_vendor(agent_name),
        created_at=_now(),
        repo_path=str(path),
        base_ref=base_ref,
    )
    return store.save(work_item, diff_text=result.stdout)


def ingest_trace(
    store: IngestStore,
    *,
    trace_path: Path,
    agent_name: str,
) -> AgentWorkItem:
    """Ingest a vendor trace/log file for normalization."""
    if not trace_path.is_file():
        raise ValueError(f"trace file not found: {trace_path}")
    trace_text = trace_path.read_text(encoding="utf-8", errors="replace")
    work_item = AgentWorkItem(
        id=_work_item_id("trace"),
        source_type="trace",
        source_ref=str(trace_path),
        agent_name=agent_name,
        agent_vendor=detect_vendor(agent_name),
        created_at=_now(),
    )
    return store.save(work_item, trace_text=trace_text)
