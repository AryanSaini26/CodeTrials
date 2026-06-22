"""Stable in-memory result models shared by orchestration and reporting."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from codetrials.git.diff import DiffResult
from codetrials.runtime import CommandResult
from codetrials.verify import VerificationResult

Severity = Literal["info", "low", "medium", "high", "critical"]
RunStatus = Literal["passed", "failed", "blocked", "error"]
Grade = Literal["A", "B", "C", "D", "F"]


@dataclass(frozen=True, slots=True)
class Finding:
    category: str
    severity: Severity
    message: str
    blocking: bool = False
    file_path: str | None = None


@dataclass(frozen=True, slots=True)
class ScoreBreakdown:
    verification_score: float
    task_score: float
    scope_score: float
    efficiency_score: float
    artifact_score: float
    risk_penalty: float
    final_score: float
    grade: Grade


@dataclass(frozen=True, slots=True)
class RunResult:
    run_id: str
    suite_name: str
    agent_name: str
    task_id: str
    task_title: str
    status: RunStatus
    base_commit: str
    duration_ms: int
    setup_commands: tuple[CommandResult, ...]
    agent_command: CommandResult | None
    verifications: tuple[VerificationResult, ...]
    diff: DiffResult
    findings: tuple[Finding, ...]
    score: ScoreBreakdown
    artifact_directory: str
    worktree_path: str | None = None
    error: str | None = None

