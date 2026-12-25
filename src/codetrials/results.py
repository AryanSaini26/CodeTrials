"""Stable in-memory result models shared by orchestration and reporting."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from codetrials.git.diff import DiffResult
from codetrials.verify import VerificationResult

if TYPE_CHECKING:
    # Imported lazily to avoid a runtime import cycle:
    # results -> runtime -> db.models -> db (repository) -> results.
    # CommandResult is only referenced in annotations (PEP 563 strings).
    from codetrials.runtime import CommandResult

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
    suite_run_id: str = ""
    attempt: int = 1
    estimated_cost_usd: float | None = None
    cost_available: bool = False
    task_tags: tuple[str, ...] = ()
    baseline_evaluated: bool = False
    baseline_valid: bool | None = None
    baseline_invalid_reason: str | None = None
    reference_evaluated: bool = False
    reference_passed: bool | None = None
    reference_ref: str | None = None
    sandbox: str = "worktree"
    differential_evaluated: bool = False
    differential_divergence_count: int = 0
    differential_hidden_divergence_count: int = 0
    flight_recorded: bool = False
    commands_recorded: int = 0
    network_attempts: int = 0
    baseline_reproduced: bool = False


@dataclass(frozen=True, slots=True)
class SuiteRunResult:
    suite_run_id: str
    suite_name: str
    suite_path: str
    repo_root: str
    base_commit: str
    started_at: str
    finished_at: str
    status: RunStatus
    artifact_directory: str
    runs: tuple[RunResult, ...]

    @property
    def average_score(self) -> float:
        if not self.runs:
            return 0.0
        return round(sum(run.score.final_score for run in self.runs) / len(self.runs), 2)
