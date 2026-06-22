"""End-to-end execution orchestration for CodeTrials runs."""

from __future__ import annotations

import time
import uuid
from dataclasses import asdict
from pathlib import Path

from codetrials.agents import AgentContext, AgentRegistry
from codetrials.git import WorktreeManager, discover_repository
from codetrials.git.diff import DiffResult, capture_diff
from codetrials.planner import PlannedRun
from codetrials.report import write_reports
from codetrials.results import Finding, RunResult, RunStatus, ScoreBreakdown
from codetrials.risk import evaluate_findings
from codetrials.runtime import CommandResult, CommandRunner
from codetrials.score import calculate_score
from codetrials.storage import ArtifactStore
from codetrials.verify import VerificationEngine, VerificationResult


class RunOrchestrator:
    def __init__(
        self,
        runner: CommandRunner | None = None,
        registry: AgentRegistry | None = None,
    ) -> None:
        self.runner = runner or CommandRunner()
        self.registry = registry or AgentRegistry(self.runner)
        self.verifier = VerificationEngine(self.runner)

    def execute(
        self,
        plan: tuple[PlannedRun, ...],
        *,
        suite_name: str,
        allow_dirty: bool = False,
        keep_worktrees: bool = False,
        debug: bool = False,
    ) -> tuple[RunResult, ...]:
        results: list[RunResult] = []
        for planned_run in plan:
            try:
                result = self._execute_one(
                    planned_run,
                    suite_name=suite_name,
                    allow_dirty=allow_dirty,
                    keep_worktrees=keep_worktrees,
                    debug=debug,
                )
            except Exception as error:
                result = self._error_result(planned_run, suite_name, error)
            results.append(result)
        return tuple(results)

    def _execute_one(
        self,
        planned: PlannedRun,
        *,
        suite_name: str,
        allow_dirty: bool,
        keep_worktrees: bool,
        debug: bool,
    ) -> RunResult:
        started = time.monotonic()
        repository = discover_repository(
            planned.repository_path,
            base_ref=planned.base_ref,
            allow_dirty=allow_dirty,
        )
        run_id = _run_id(planned.agent.name, planned.task.id)
        store = ArtifactStore(repository.root, run_id)
        manager = WorktreeManager(repository.root)
        task_payload = planned.task.model_dump(mode="json")
        task_record = store.write_json("task.json", task_payload, kind="task")
        prompt_record = store.write_text("prompt.txt", planned.task.prompt, kind="prompt")
        worktree: Path | None = None
        setup_results: list[CommandResult] = []
        agent_result: CommandResult | None = None
        verifications: tuple[VerificationResult, ...] = ()
        diff = _empty_diff()
        findings: tuple[Finding, ...] = ()
        score = _failed_score()
        status: RunStatus = "error"
        error_message: str | None = None

        try:
            worktree = manager.create(run_id, repository.base_commit)
            sequence = 1
            for index, setup in enumerate(planned.setup, start=1):
                result = self.runner.run(
                    setup,
                    cwd=worktree,
                    timeout_seconds=planned.timeout_seconds,
                )
                setup_results.append(result)
                store.record_command(f"setup-{index}", sequence, result)
                sequence += 1
                if not result.succeeded:
                    break

            setup_succeeded = all(result.succeeded for result in setup_results)
            if setup_succeeded:
                agent = self.registry.create(planned.agent)
                outcome = agent.run(
                    AgentContext(
                        run_id=run_id,
                        worktree=worktree,
                        task_file=store.run_root / task_record.relative_path,
                        prompt_file=store.run_root / prompt_record.relative_path,
                        timeout_seconds=planned.timeout_seconds,
                    )
                )
                agent_result = outcome.command
                store.record_command("agent", sequence, agent_result)
                sequence += 1

            diff = capture_diff(worktree)
            store.write_text("diff.patch", diff.patch, kind="diff")
            store.write_json("diff-summary.json", _diff_payload(diff), kind="diff_summary")

            if setup_succeeded:
                verifications = self.verifier.run(
                    planned.verify,
                    cwd=worktree,
                    default_timeout_seconds=planned.timeout_seconds,
                )
                for verification in verifications:
                    store.record_command(
                        f"verify-{verification.name}", sequence, verification.command
                    )
                    sequence += 1
            store.write_json(
                "verify/results.json",
                [_verification_payload(result) for result in verifications],
                kind="verification",
            )

            findings = evaluate_findings(
                planned.task, diff, verifications, planned.risk_policy
            )
            store.write_json(
                "findings.json", [asdict(finding) for finding in findings], kind="findings"
            )
            duration_ms = round((time.monotonic() - started) * 1000)
            score = calculate_score(
                task=planned.task,
                verifications=verifications,
                diff=diff,
                findings=findings,
                duration_ms=duration_ms,
                timeout_seconds=planned.timeout_seconds,
                artifacts_complete=True,
            )
            store.write_json("score.json", asdict(score), kind="score")
            status = _status(setup_results, agent_result, verifications, findings, diff, planned)
        except Exception as error:
            error_message = str(error)
            store.write_json(
                "error.json", {"message": error_message, "type": type(error).__name__}, kind="error"
            )
        finally:
            duration_ms = round((time.monotonic() - started) * 1000)
            should_keep = keep_worktrees or (debug and status != "passed")
            if worktree is not None and not should_keep:
                manager.cleanup(run_id)

        result = RunResult(
            run_id=run_id,
            suite_name=suite_name,
            agent_name=planned.agent.name,
            task_id=planned.task.id,
            task_title=planned.task.title,
            status=status,
            base_commit=repository.base_commit,
            duration_ms=duration_ms,
            setup_commands=tuple(setup_results),
            agent_command=agent_result,
            verifications=verifications,
            diff=diff,
            findings=findings,
            score=score,
            artifact_directory=str(store.run_root),
            worktree_path=str(worktree) if should_keep and worktree is not None else None,
            error=error_message,
        )
        write_reports(store, result)
        store.write_json("metadata.json", _result_metadata(result), kind="metadata")
        return result

    @staticmethod
    def _error_result(planned: PlannedRun, suite_name: str, error: Exception) -> RunResult:
        return RunResult(
            run_id=_run_id(planned.agent.name, planned.task.id),
            suite_name=suite_name,
            agent_name=planned.agent.name,
            task_id=planned.task.id,
            task_title=planned.task.title,
            status="error",
            base_commit="",
            duration_ms=0,
            setup_commands=(),
            agent_command=None,
            verifications=(),
            diff=_empty_diff(),
            findings=(),
            score=_failed_score(),
            artifact_directory="",
            error=str(error),
        )


def _status(
    setup: list[CommandResult],
    agent: CommandResult | None,
    verifications: tuple[VerificationResult, ...],
    findings: tuple[Finding, ...],
    diff: DiffResult,
    planned: PlannedRun,
) -> RunStatus:
    if any(finding.blocking for finding in findings):
        return "blocked"
    if any(not result.succeeded for result in setup):
        return "failed"
    if agent is None or not agent.succeeded:
        return "failed"
    if any(result.required and not result.passed for result in verifications):
        return "failed"
    if planned.task.expectations.require_diff and not diff.files:
        return "failed"
    return "passed"


def _run_id(agent: str, task: str) -> str:
    safe_agent = _slug(agent)
    safe_task = _slug(task)
    return f"run-{safe_agent}-{safe_task}-{uuid.uuid4().hex[:8]}"


def _slug(value: str) -> str:
    normalized = "".join(
        character.lower() if character.isalnum() else "-" for character in value
    )
    return normalized.strip("-")


def _empty_diff() -> DiffResult:
    return DiffResult(patch="", files=(), lines_added=0, lines_deleted=0, binary_files=0)


def _failed_score() -> ScoreBreakdown:
    return ScoreBreakdown(0, 0, 0, 0, 0, 0, 0, "F")


def _diff_payload(diff: DiffResult) -> dict[str, object]:
    return {
        "binary_files": diff.binary_files,
        "files": list(diff.files),
        "files_changed": diff.files_changed,
        "lines_added": diff.lines_added,
        "lines_deleted": diff.lines_deleted,
    }


def _verification_payload(result: VerificationResult) -> dict[str, object]:
    return {
        "duration_ms": result.command.duration_ms,
        "exit_code": result.command.exit_code,
        "name": result.name,
        "passed": result.passed,
        "required": result.required,
        "timed_out": result.command.timed_out,
        "weight": result.weight,
    }


def _result_metadata(result: RunResult) -> dict[str, object]:
    return {
        "agent": result.agent_name,
        "base_commit": result.base_commit,
        "duration_ms": result.duration_ms,
        "run_id": result.run_id,
        "status": result.status,
        "suite": result.suite_name,
        "task_id": result.task_id,
        "worktree_path": result.worktree_path,
    }
