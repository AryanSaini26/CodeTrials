"""End-to-end execution orchestration for CodeTrials runs."""

from __future__ import annotations

import time
import uuid
from dataclasses import asdict, replace
from datetime import UTC, datetime
from pathlib import Path

from codetrials.agents import AgentContext, AgentRegistry
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.git import WorktreeManager, discover_repository
from codetrials.git.diff import DiffResult, capture_diff
from codetrials.planner import PlannedRun
from codetrials.report import write_reports, write_suite_reports
from codetrials.results import (
    Finding,
    RunResult,
    RunStatus,
    ScoreBreakdown,
    SuiteRunResult,
)
from codetrials.risk import evaluate_findings, scan_and_redact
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
        suite_path: Path | None = None,
        allow_dirty: bool = False,
        keep_worktrees: bool = False,
        debug: bool = False,
    ) -> SuiteRunResult:
        if not plan:
            raise ValueError("execution plan must contain at least one run")
        started_at = datetime.now(UTC).isoformat()
        repository = discover_repository(
            plan[0].repository_path,
            base_ref=plan[0].base_ref,
            allow_dirty=allow_dirty,
        )
        suite_run_id = _suite_run_id(suite_name)
        suite_root = repository.root / ".codetrials" / "runs" / suite_run_id
        suite_root.mkdir(parents=True, exist_ok=True)
        history = RunRepository(repository.root)
        suite_record = SuiteRunRecord(
            id=suite_run_id,
            suite_name=suite_name,
            suite_path=str(suite_path or ""),
            repo_root=str(repository.root),
            base_commit=repository.base_commit,
            started_at=started_at,
            finished_at=None,
            status="running",
            total_runs=0,
            passed_runs=0,
            failed_runs=0,
            blocked_runs=0,
            error_runs=0,
            average_score=0,
            artifact_directory=str(suite_root),
            report_json_path=None,
            report_html_path=None,
        )
        history.insert_suite_run(suite_record)
        results: list[RunResult] = []
        for planned_run in plan:
            try:
                result = self._execute_one(
                    planned_run,
                    suite_name=suite_name,
                    suite_run_id=suite_run_id,
                    allow_dirty=allow_dirty,
                    keep_worktrees=keep_worktrees,
                    debug=debug,
                )
            except Exception as error:
                result = self._error_result(planned_run, suite_name, suite_run_id, error)
            results.append(result)
            history.insert_agent_run(suite_run_id, result)
        finished_at = datetime.now(UTC).isoformat()
        status = _suite_status(results)
        counts = {
            name: sum(run.status == name for run in results)
            for name in ("passed", "failed", "blocked", "error")
        }
        average = round(sum(run.score.final_score for run in results) / len(results), 2)
        suite_result = SuiteRunResult(
            suite_run_id=suite_run_id,
            suite_name=suite_name,
            suite_path=str(suite_path or ""),
            repo_root=str(repository.root),
            base_commit=repository.base_commit,
            started_at=started_at,
            finished_at=finished_at,
            status=status,
            artifact_directory=str(suite_root),
            runs=tuple(results),
        )
        json_report, html_report = write_suite_reports(suite_result)
        history.update_suite_run(
            replace(
                suite_record,
                finished_at=finished_at,
                status=status,
                total_runs=len(results),
                passed_runs=counts["passed"],
                failed_runs=counts["failed"],
                blocked_runs=counts["blocked"],
                error_runs=counts["error"],
                average_score=average,
                report_json_path=str(json_report),
                report_html_path=str(html_report),
            )
        )
        return suite_result

    def _execute_one(
        self,
        planned: PlannedRun,
        *,
        suite_name: str,
        suite_run_id: str,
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
        run_id = _run_id(planned.agent.name, planned.task.id, planned.attempt)
        store = ArtifactStore(
            repository.root,
            run_id,
            suite_run_id=suite_run_id,
            agent_name=planned.agent.name,
            task_id=planned.task.id,
            attempt=planned.attempt,
        )
        manager = WorktreeManager(repository.root)
        safe_prompt = scan_and_redact(planned.task.prompt, "prompt.txt")
        task_payload = planned.task.model_dump(mode="json")
        task_payload["prompt"] = safe_prompt.text
        task_record = store.write_json("task.json", task_payload, kind="task")
        prompt_record = store.write_text("prompt.txt", safe_prompt.text, kind="prompt")
        worktree: Path | None = None
        setup_results: list[CommandResult] = []
        agent_result: CommandResult | None = None
        verifications: tuple[VerificationResult, ...] = ()
        diff = _empty_diff()
        findings: tuple[Finding, ...] = ()
        secret_findings: list[Finding] = [
            _secret_finding(match.kind, match.source) for match in safe_prompt.matches
        ]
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
                result, detected = _sanitize_command(result, f"setup-{index}")
                secret_findings.extend(detected)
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
                agent_result, detected = _sanitize_command(outcome.command, "agent")
                secret_findings.extend(detected)
                store.record_command("agent", sequence, agent_result)
                sequence += 1

            diff = capture_diff(worktree)
            safe_patch = scan_and_redact(diff.patch, "diff.patch")
            secret_findings.extend(
                _secret_finding(match.kind, match.source) for match in safe_patch.matches
            )
            diff = replace(diff, patch=safe_patch.text)
            store.write_text("diff.patch", diff.patch, kind="diff")
            store.write_json("diff-summary.json", _diff_payload(diff), kind="diff_summary")

            if setup_succeeded:
                verifications = self.verifier.run(
                    planned.verify,
                    cwd=worktree,
                    default_timeout_seconds=planned.timeout_seconds,
                )
                sanitized: list[VerificationResult] = []
                for verification in verifications:
                    command, detected = _sanitize_command(
                        verification.command, f"verify-{verification.name}"
                    )
                    secret_findings.extend(detected)
                    verification = replace(verification, command=command)
                    sanitized.append(verification)
                    store.record_command(
                        f"verify-{verification.name}", sequence, verification.command
                    )
                    sequence += 1
                verifications = tuple(sanitized)
            store.write_json(
                "verify/results.json",
                [_verification_payload(result) for result in verifications],
                kind="verification",
            )

            findings = (
                *secret_findings,
                *evaluate_findings(planned.task, diff, verifications, planned.risk_policy),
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
            has_secret = any(finding.category == "secret_detected" for finding in findings)
            should_keep = (keep_worktrees or (debug and status != "passed")) and not has_secret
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
            suite_run_id=suite_run_id,
            attempt=planned.attempt,
            estimated_cost_usd=estimate_cost(planned, duration_ms),
            cost_available=planned.agent.cost is not None,
        )
        write_reports(store, result)
        store.write_json("metadata.json", _result_metadata(result), kind="metadata")
        return result

    @staticmethod
    def _error_result(
        planned: PlannedRun, suite_name: str, suite_run_id: str, error: Exception
    ) -> RunResult:
        return RunResult(
            run_id=_run_id(planned.agent.name, planned.task.id, planned.attempt),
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
            suite_run_id=suite_run_id,
            attempt=planned.attempt,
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


def _run_id(agent: str, task: str, attempt: int) -> str:
    safe_agent = _slug(agent)
    safe_task = _slug(task)
    return f"run-{safe_agent}-{safe_task}-attempt-{attempt}-{uuid.uuid4().hex[:8]}"


def _suite_run_id(suite_name: str) -> str:
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    return f"suite-{_slug(suite_name)}-{timestamp}-{uuid.uuid4().hex[:8]}"


def _suite_status(results: list[RunResult]) -> RunStatus:
    statuses = {result.status for result in results}
    for status in ("error", "blocked", "failed"):
        if status in statuses:
            return status
    return "passed"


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
        "estimated_cost_usd": result.estimated_cost_usd,
        "cost_available": result.cost_available,
    }


def _sanitize_command(
    result: CommandResult, source: str
) -> tuple[CommandResult, list[Finding]]:
    stdout = scan_and_redact(result.stdout, f"{source}.stdout")
    stderr = scan_and_redact(result.stderr, f"{source}.stderr")
    findings = [
        _secret_finding(match.kind, match.source)
        for match in (*stdout.matches, *stderr.matches)
    ]
    return replace(result, stdout=stdout.text, stderr=stderr.text), findings


def _secret_finding(kind: str, source: str) -> Finding:
    return Finding(
        category="secret_detected",
        severity="critical",
        message=f"Potential {kind} detected and redacted in {source}.",
        blocking=True,
    )


def estimate_cost(planned: PlannedRun, duration_ms: int) -> float | None:
    if planned.agent.cost is None:
        return None
    cost = planned.agent.cost
    return round(cost.fixed_per_run_usd + cost.per_minute_usd * duration_ms / 60_000, 6)
