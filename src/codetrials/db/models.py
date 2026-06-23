"""Typed database record projections."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SuiteRunRecord:
    id: str
    suite_name: str
    suite_path: str
    repo_root: str
    base_commit: str | None
    started_at: str
    finished_at: str | None
    status: str
    total_runs: int
    passed_runs: int
    failed_runs: int
    blocked_runs: int
    error_runs: int
    average_score: float
    artifact_directory: str
    report_json_path: str | None
    report_html_path: str | None


@dataclass(frozen=True, slots=True)
class AgentRunRecord:
    id: str
    suite_run_id: str
    run_id: str
    agent_name: str
    task_id: str
    task_title: str
    attempt: int
    status: str
    grade: str
    final_score: float
    risk_penalty: float
    duration_ms: int
    base_commit: str | None
    artifact_directory: str
    worktree_path: str | None
    error: str | None
    estimated_cost_usd: float | None
    cost_available: bool
    task_tags: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class FindingRecord:
    agent_run_id: str
    category: str
    severity: str
    message: str
    blocking: bool
    file_path: str | None
