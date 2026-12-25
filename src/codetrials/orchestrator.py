"""End-to-end execution orchestration for CodeTrials runs."""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from dataclasses import asdict, replace
from datetime import UTC, datetime
from pathlib import Path

from codetrials.agents import AgentContext, AgentRegistry
from codetrials.analysis import analyze_reliability, analyze_trust, compare_suite
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.git import WorktreeManager, discover_repository
from codetrials.git.diff import DiffResult, capture_diff
from codetrials.oracle import DifferentialResult, evaluate_differential
from codetrials.orchestrator_parallel import execute_runs
from codetrials.planner import PlannedRun
from codetrials.recorder import FlightRecorder, NetworkAttempt, RecordedCommand
from codetrials.report import write_reports, write_suite_reports
from codetrials.results import (
    Finding,
    RunResult,
    RunStatus,
    ScoreBreakdown,
    SuiteRunResult,
)
from codetrials.risk import (
    detect_dangerous_commands,
    evaluate_findings,
    scan_and_redact,
)
from codetrials.runtime import CommandResult, CommandRunner
from codetrials.sandbox import Sandbox, WorktreeSandbox
from codetrials.score import calculate_score
from codetrials.security import analyze_diff
from codetrials.storage import ArtifactRecord, ArtifactStore
from codetrials.trace import EventType, TraceRecorder
from codetrials.trace.events import Severity as TraceSeverity
from codetrials.verify import (
    BaselineEvaluation,
    ReferenceEvaluation,
    VerificationEngine,
    VerificationResult,
    evaluate_baseline,
    evaluate_reference,
    redact_hidden_output,
)


class RunOrchestrator:
    def __init__(
        self,
        runner: CommandRunner | None = None,
        registry: AgentRegistry | None = None,
    ) -> None:
        self.runner = runner or CommandRunner()
        self.registry = registry or AgentRegistry(self.runner)
        self.verifier = VerificationEngine(self.runner)
        self._sandbox: Sandbox = WorktreeSandbox(self.runner)
        self._record_commands = False

    def execute(
        self,
        plan: tuple[PlannedRun, ...],
        *,
        suite_name: str,
        suite_path: Path | None = None,
        allow_dirty: bool = False,
        keep_worktrees: bool = False,
        debug: bool = False,
        trace: bool = True,
        sandbox: Sandbox | None = None,
        parallel: int = 1,
        record_commands: bool = False,
    ) -> SuiteRunResult:
        if not plan:
            raise ValueError("execution plan must contain at least one run")
        if parallel < 1:
            raise ValueError("parallel must be a positive integer")
        if sandbox is not None:
            self._sandbox = sandbox
        self._record_commands = record_commands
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

        def make_task(planned_run: PlannedRun) -> Callable[[], RunResult]:
            def task() -> RunResult:
                try:
                    return self._execute_one(
                        planned_run,
                        suite_name=suite_name,
                        suite_run_id=suite_run_id,
                        allow_dirty=allow_dirty,
                        keep_worktrees=keep_worktrees,
                        debug=debug,
                        trace=trace,
                    )
                except Exception as error:
                    return self._error_result(planned_run, suite_name, suite_run_id, error)

            return task

        results = execute_runs(
            [make_task(planned_run) for planned_run in plan],
            max_workers=parallel,
        )
        for result in results:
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
        comparison = compare_suite(history, suite_run_id)
        reliability = analyze_reliability(history, suite_run_id)
        trust = analyze_trust(history, suite_run_id)
        json_report, html_report = write_suite_reports(
            suite_result,
            comparison=comparison,
            reliability=reliability,
            trust=trust,
        )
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
        trace: bool,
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
        recorder = (
            TraceRecorder(
                store.run_root / "trace.jsonl",
                run_id=run_id,
                suite_run_id=suite_run_id,
                agent_name=planned.agent.name,
                task_id=planned.task.id,
                attempt=planned.attempt,
            )
            if trace
            else None
        )
        _emit_trace(
            recorder,
            "session_started",
            message="Agent attempt started.",
            data={
                "base_ref": planned.base_ref,
                "timeout_seconds": planned.timeout_seconds,
            },
        )
        manager = WorktreeManager(repository.root)
        safe_prompt = scan_and_redact(planned.task.prompt, "prompt.txt")
        task_payload = planned.task.model_dump(mode="json")
        task_payload["prompt"] = safe_prompt.text
        task_record = store.write_json("task.json", task_payload, kind="task")
        prompt_record = store.write_text("prompt.txt", safe_prompt.text, kind="prompt")
        _trace_artifact(recorder, task_record)
        _trace_artifact(recorder, prompt_record)
        worktree: Path | None = None
        setup_results: list[CommandResult] = []
        agent_result: CommandResult | None = None
        verifications: tuple[VerificationResult, ...] = ()
        diff = _empty_diff()
        findings: tuple[Finding, ...] = ()
        secret_findings: list[Finding] = [
            _secret_finding(match.kind, match.source) for match in safe_prompt.matches
        ]
        for finding in secret_findings:
            _trace_secret(recorder, finding)
        score = _failed_score()
        status: RunStatus = "error"
        error_message: str | None = None
        baseline = BaselineEvaluation(evaluated=False, valid=True, invalid_reason=None, checks=())
        reference = ReferenceEvaluation(
            evaluated=False, all_passed=False, reference_ref=planned.reference_ref, checks=()
        )
        differential = DifferentialResult(
            evaluated=False, reference_ref=planned.reference_ref, probes=()
        )
        baseline_findings: list[Finding] = []
        differential_findings: list[Finding] = []
        flight: FlightRecorder | None = None
        flight_records: tuple[RecordedCommand, ...] = ()
        flight_network: tuple[NetworkAttempt, ...] = ()

        try:
            worktree = manager.create(run_id, repository.base_commit)
            git_pointer = (worktree / ".git").read_bytes()
            runner = self._sandbox.command_runner(worktree)
            if self._record_commands and self._sandbox.kind == "worktree":
                flight = FlightRecorder(root=store.run_root / "flight")
                flight.install()
                runner = CommandRunner(extra_env=flight.environment())
            verifier = VerificationEngine(runner)
            registry = AgentRegistry(runner)
            _emit_trace(
                recorder,
                "worktree_snapshot",
                message="Detached worktree created.",
                data={
                    "base_commit": repository.base_commit,
                    "worktree": worktree,
                    "sandbox": self._sandbox.kind,
                },
            )
            baseline = evaluate_baseline(
                manager=manager,
                verifier=verifier,
                sandbox=self._sandbox,
                run_id=run_id,
                base_commit=repository.base_commit,
                steps=planned.baseline_verify,
                default_timeout_seconds=planned.timeout_seconds,
            )
            if baseline.evaluated:
                baseline_record = store.write_json(
                    "verify/baseline.json",
                    {
                        "valid": baseline.valid,
                        "invalid_reason": baseline.invalid_reason,
                        "checks": [_verification_payload(check) for check in baseline.checks],
                    },
                    kind="baseline",
                )
                _trace_artifact(recorder, baseline_record)
                if not baseline.valid:
                    finding = Finding(
                        category="baseline_invalid",
                        severity="high",
                        message=baseline.invalid_reason
                        or "Baseline expectation was not met; task is invalid.",
                        blocking=True,
                    )
                    baseline_findings.append(finding)
                    _emit_trace(
                        recorder,
                        "finding",
                        severity="error",
                        message=finding.message,
                        data={"blocking": True, "category": finding.category},
                    )
            sequence = 1
            for index, setup in enumerate(planned.setup, start=1):
                phase = f"setup-{index}"
                _trace_command_started(recorder, phase, setup)
                result = runner.run(
                    setup,
                    cwd=worktree,
                    timeout_seconds=planned.timeout_seconds,
                )
                result, detected = _sanitize_command(result, phase)
                secret_findings.extend(detected)
                for finding in detected:
                    _trace_secret(recorder, finding)
                setup_results.append(result)
                records = store.record_command(phase, sequence, result)
                _trace_command_finished(recorder, phase, result, records)
                sequence += 1
                if not result.succeeded:
                    break

            setup_succeeded = all(result.succeeded for result in setup_results)
            if setup_succeeded:
                agent = registry.create(planned.agent)
                _trace_command_started(recorder, "agent", planned.agent.command_template)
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
                for finding in detected:
                    _trace_secret(recorder, finding)
                records = store.record_command("agent", sequence, agent_result)
                _trace_command_finished(recorder, "agent", agent_result, records)
                sequence += 1

            diff = capture_diff(worktree, expected_pointer=git_pointer)
            safe_patch = scan_and_redact(diff.patch, "diff.patch")
            patch_secret_findings = [
                _secret_finding(match.kind, match.source) for match in safe_patch.matches
            ]
            secret_findings.extend(patch_secret_findings)
            for finding in patch_secret_findings:
                _trace_secret(recorder, finding)
            diff = replace(diff, patch=safe_patch.text)
            patch_record = store.write_text("diff.patch", diff.patch, kind="diff")
            summary_record = store.write_json(
                "diff-summary.json", _diff_payload(diff), kind="diff_summary"
            )
            _emit_trace(
                recorder,
                "diff_captured",
                message=f"Captured {diff.files_changed} changed file(s).",
                data={
                    **_diff_payload(diff),
                    "patch_path": patch_record.relative_path,
                    "summary_path": summary_record.relative_path,
                },
            )
            for change in diff.changes:
                _emit_trace(
                    recorder,
                    "changed_file",
                    data={
                        "change_type": change.change_type,
                        "old_path": change.old_path,
                        "path": change.path,
                    },
                )

            if setup_succeeded:
                sanitized: list[VerificationResult] = []
                for step in planned.verify:
                    phase = f"verify-{step.name}"
                    _trace_command_started(recorder, phase, step.command)
                    verification = verifier.run_step(
                        step,
                        cwd=worktree,
                        default_timeout_seconds=planned.timeout_seconds,
                    )
                    command, detected = _sanitize_command(verification.command, phase)
                    secret_findings.extend(detected)
                    for finding in detected:
                        _trace_secret(recorder, finding)
                    verification = replace(verification, command=command)
                    sanitized.append(verification)
                    recorded_command = redact_hidden_output(
                        verification, reveal_hidden_output=planned.reveal_hidden_output
                    )
                    records = store.record_command(phase, sequence, recorded_command)
                    _trace_command_finished(
                        recorder,
                        phase,
                        recorded_command,
                        records,
                        data={
                            "name": verification.name,
                            "passed": verification.passed,
                            "meets_expectation": verification.meets_expectation,
                            "required": verification.required,
                            "weight": verification.weight,
                            "visibility": verification.visibility,
                            "expected": verification.expected,
                        },
                    )
                    sequence += 1
                verifications = tuple(sanitized)
            verification_record = store.write_json(
                "verify/results.json",
                [_verification_payload(result) for result in verifications],
                kind="verification",
            )
            _trace_artifact(recorder, verification_record)

            reference = evaluate_reference(
                manager=manager,
                verifier=verifier,
                sandbox=self._sandbox,
                run_id=run_id,
                reference_ref=planned.reference_ref,
                steps=planned.verify,
                default_timeout_seconds=planned.timeout_seconds,
            )
            if reference.evaluated:
                reference_record = store.write_json(
                    "verify/reference.json",
                    {
                        "reference_ref": reference.reference_ref,
                        "all_passed": reference.all_passed,
                        "checks": [_verification_payload(check) for check in reference.checks],
                    },
                    kind="reference",
                )
                _trace_artifact(recorder, reference_record)

            differential = evaluate_differential(
                manager=manager,
                runner=runner,
                sandbox=self._sandbox,
                run_id=run_id,
                reference_ref=planned.reference_ref,
                agent_worktree=worktree,
                probes=planned.differential_probes,
                default_timeout_seconds=planned.timeout_seconds,
                reveal_hidden_output=planned.reveal_hidden_output,
            )
            if differential.evaluated:
                differential_record = store.write_json(
                    "verify/differential.json",
                    _differential_payload(differential),
                    kind="differential",
                )
                _trace_artifact(recorder, differential_record)
                blocking = "reference_divergence" in set(planned.risk_policy.block_on)
                for probe in differential.probes:
                    if not probe.diverged:
                        continue
                    label = probe.name if not probe.hidden else "a hidden probe"
                    finding = Finding(
                        category="reference_divergence",
                        severity="medium",
                        message=(
                            f"Agent behaviour diverges from the reference solution "
                            f"on {label} ({', '.join(probe.divergence_fields)})."
                        ),
                        blocking=blocking,
                    )
                    differential_findings.append(finding)
                    _emit_trace(
                        recorder,
                        "finding",
                        severity="warning",
                        message=finding.message,
                        data={"category": finding.category, "probe": label},
                    )

            command_argvs = [result.argv for result in setup_results]
            if agent_result is not None:
                command_argvs.append(agent_result.argv)
            code_findings = [
                Finding(
                    category="insecure_code",
                    severity=item.severity,  # type: ignore[arg-type]
                    message=f"{item.message} ({item.rule_id} in {item.file})",
                    file_path=item.file,
                )
                for item in analyze_diff(diff.patch)
            ]
            findings = (
                *secret_findings,
                *baseline_findings,
                *differential_findings,
                *code_findings,
                *detect_dangerous_commands(command_argvs, planned.risk_policy),
                *evaluate_findings(planned.task, diff, verifications, planned.risk_policy),
            )
            findings_record = store.write_json(
                "findings.json", [asdict(finding) for finding in findings], kind="findings"
            )
            _trace_artifact(recorder, findings_record)
            for finding in findings:
                _emit_trace(
                    recorder,
                    "finding",
                    severity=_trace_finding_severity(finding.severity),
                    message=finding.message,
                    data={
                        "blocking": finding.blocking,
                        "category": finding.category,
                        "file_path": finding.file_path,
                    },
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
            score_record = store.write_json("score.json", asdict(score), kind="score")
            _trace_artifact(recorder, score_record)
            _emit_trace(
                recorder,
                "score_calculated",
                message=f"Score {score.final_score:.2f} ({score.grade}).",
                data=asdict(score),
            )
            if flight is not None:
                flight_records = flight.records()
                flight_network = flight.network()
                commands_record = store.write_json(
                    "flight/commands.json",
                    _flight_commands_payload(flight_records),
                    kind="flight_commands",
                )
                network_record = store.write_json(
                    "flight/network.json",
                    _flight_network_payload(flight_network),
                    kind="flight_network",
                )
                _trace_artifact(recorder, commands_record)
                _trace_artifact(recorder, network_record)
                flight.discard_log()
                _emit_trace(
                    recorder,
                    "commands_recorded",
                    message=f"Recorded {len(flight_records)} command invocation(s).",
                    data={
                        "count": len(flight_records),
                        "network_attempts": len(flight_network),
                    },
                )
                for attempt_record in flight_network:
                    _emit_trace(
                        recorder,
                        "network_attempt",
                        severity="warning",
                        message=f"Network access via {attempt_record.via}.",
                        data={
                            "command": attempt_record.command,
                            "via": attempt_record.via,
                            "host": attempt_record.host,
                            "target": attempt_record.target,
                        },
                    )
            status = _status(setup_results, agent_result, verifications, findings, diff, planned)
        except Exception as error:
            error_message = scan_and_redact(str(error), "error.message").text
            error_record = store.write_json(
                "error.json", {"message": error_message, "type": type(error).__name__}, kind="error"
            )
            _trace_artifact(recorder, error_record)
            _emit_trace(
                recorder,
                "error",
                severity="error",
                message=error_message,
                data={"error_type": type(error).__name__},
            )
        finally:
            duration_ms = round((time.monotonic() - started) * 1000)
            has_secret = bool(secret_findings) or any(
                finding.category == "secret_detected" for finding in findings
            )
            should_keep = (keep_worktrees or (debug and status != "passed")) and not has_secret
            if worktree is not None and not should_keep:
                try:
                    manager.cleanup(run_id)
                except Exception as cleanup_error:
                    status = "error"
                    error_message = scan_and_redact(str(cleanup_error), "cleanup.error").text
                    _emit_trace(
                        recorder,
                        "error",
                        severity="error",
                        message=error_message,
                        data={"error_type": type(cleanup_error).__name__, "phase": "cleanup"},
                    )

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
            task_tags=tuple(planned.task.tags),
            baseline_evaluated=baseline.evaluated,
            baseline_reproduced=baseline.valid and any(
                old.expected == "fail" and new.expected == "pass" and new.required
                and old.command == new.command
                for old in planned.baseline_verify for new in planned.verify
            ),
            baseline_valid=baseline.valid if baseline.evaluated else None,
            baseline_invalid_reason=baseline.invalid_reason,
            reference_evaluated=reference.evaluated,
            reference_passed=reference.all_passed if reference.evaluated else None,
            reference_ref=planned.reference_ref,
            sandbox=self._sandbox.kind,
            differential_evaluated=differential.evaluated,
            differential_divergence_count=differential.divergence_count,
            differential_hidden_divergence_count=differential.hidden_divergence_count,
            flight_recorded=flight is not None,
            commands_recorded=len(flight_records),
            network_attempts=len(flight_network),
        )
        try:
            records_before_report = len(store.records)
            write_reports(store, result)
            for record in store.records[records_before_report:]:
                _trace_artifact(recorder, record)
            metadata_record = store.write_json(
                "metadata.json", _result_metadata(result), kind="metadata"
            )
            _trace_artifact(recorder, metadata_record)
        except Exception as report_error:
            _emit_trace(
                recorder,
                "error",
                severity="error",
                message=scan_and_redact(str(report_error), "report.error").text,
                data={"error_type": type(report_error).__name__, "phase": "report"},
            )
            raise
        finally:
            _emit_trace(
                recorder,
                "session_finished",
                duration_ms=duration_ms,
                severity="error" if status == "error" else "info",
                message=f"Agent attempt finished with status {status}.",
                data={"grade": score.grade, "score": score.final_score, "status": status},
            )
            if recorder is not None:
                recorder.close()
                store.register_existing("trace.jsonl", kind="trace")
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
            error=scan_and_redact(str(error), "run.error").text,
            suite_run_id=suite_run_id,
            attempt=planned.attempt,
            task_tags=tuple(planned.task.tags),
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
    if any(result.required and not result.meets_expectation for result in verifications):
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
    normalized = "".join(character.lower() if character.isalnum() else "-" for character in value)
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


def _differential_payload(result: DifferentialResult) -> dict[str, object]:
    return {
        "reference_ref": result.reference_ref,
        "divergence_count": result.divergence_count,
        "hidden_divergence_count": result.hidden_divergence_count,
        "probes": [
            {
                "name": probe.name if not probe.hidden else "[hidden]",
                "visibility": probe.visibility,
                "diverged": probe.diverged,
                "divergence_fields": list(probe.divergence_fields),
                "reference_exit_code": probe.reference_exit_code,
                "agent_exit_code": probe.agent_exit_code,
                "reference_sha256": probe.reference_sha256,
                "agent_sha256": probe.agent_sha256,
                "preview": probe.public_preview,
            }
            for probe in result.probes
        ],
    }


def _flight_commands_payload(records: tuple[RecordedCommand, ...]) -> dict[str, object]:
    return {
        "count": len(records),
        "commands": [
            {
                "timestamp": record.timestamp,
                "name": record.name,
                "args": list(record.args),
            }
            for record in records
        ],
    }


def _flight_network_payload(attempts: tuple[NetworkAttempt, ...]) -> dict[str, object]:
    return {
        "count": len(attempts),
        "attempts": [
            {
                "command": attempt.command,
                "via": attempt.via,
                "host": attempt.host,
                "target": attempt.target,
            }
            for attempt in attempts
        ],
    }


def _verification_payload(result: VerificationResult) -> dict[str, object]:
    return {
        "duration_ms": result.command.duration_ms,
        "exit_code": result.command.exit_code,
        "expected": result.expected,
        "meets_expectation": result.meets_expectation,
        "name": result.name,
        "passed": result.passed,
        "required": result.required,
        "timed_out": result.command.timed_out,
        "visibility": result.visibility,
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
        "sandbox": result.sandbox,
    }


def _sanitize_command(result: CommandResult, source: str) -> tuple[CommandResult, list[Finding]]:
    stdout = scan_and_redact(result.stdout, f"{source}.stdout")
    stderr = scan_and_redact(result.stderr, f"{source}.stderr")
    argv = tuple(scan_and_redact(arg, f"{source}.argv") for arg in result.argv)
    findings = [
        _secret_finding(match.kind, match.source)
        for item in (stdout, stderr, *argv)
        for match in item.matches
    ]
    return replace(
        result,
        argv=tuple(item.text for item in argv),
        stdout=stdout.text,
        stderr=stderr.text,
    ), findings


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


def _emit_trace(
    recorder: TraceRecorder | None,
    event_type: EventType,
    *,
    duration_ms: int | None = None,
    severity: TraceSeverity = "info",
    message: str | None = None,
    data: dict[str, object] | None = None,
) -> None:
    if recorder is not None:
        recorder.emit(
            event_type,
            duration_ms=duration_ms,
            severity=severity,
            message=message,
            data=data,
        )


def _trace_artifact(recorder: TraceRecorder | None, record: ArtifactRecord) -> None:
    _emit_trace(
        recorder,
        "artifact_registered",
        data={
            "kind": record.kind,
            "path": record.relative_path,
            "sha256": record.sha256,
            "size_bytes": record.size_bytes,
        },
    )


def _trace_command_started(recorder: TraceRecorder | None, phase: str, command: object) -> None:
    _emit_trace(
        recorder,
        "command_started",
        message=f"Command started: {phase}.",
        data={"command": command, "phase": phase},
    )


def _trace_command_finished(
    recorder: TraceRecorder | None,
    phase: str,
    result: CommandResult,
    records: tuple[ArtifactRecord, ...],
    *,
    data: dict[str, object] | None = None,
) -> None:
    stdout, stderr, metadata = records
    _emit_trace(
        recorder,
        "command_finished",
        duration_ms=result.duration_ms,
        severity="info" if result.succeeded else "error",
        message=f"Command finished: {phase}.",
        data={
            **(data or {}),
            "argv": list(result.argv),
            "exit_code": result.exit_code,
            "metadata_path": metadata.relative_path,
            "phase": phase,
            "stderr_path": stderr.relative_path,
            "stdout_path": stdout.relative_path,
            "succeeded": result.succeeded,
            "timed_out": result.timed_out,
        },
    )


def _trace_secret(recorder: TraceRecorder | None, finding: Finding) -> None:
    _emit_trace(
        recorder,
        "secret_detected",
        severity="critical",
        message=finding.message,
        data={"category": finding.category, "source": finding.message.rsplit(" in ", 1)[-1]},
    )


def _trace_finding_severity(severity: str) -> TraceSeverity:
    levels: dict[str, TraceSeverity] = {
        "info": "info",
        "low": "info",
        "medium": "warning",
        "high": "error",
        "critical": "critical",
    }
    return levels.get(severity, "warning")
