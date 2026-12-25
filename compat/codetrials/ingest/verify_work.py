"""Independently verify ingested agent work by applying and testing the diff.

An external agent may *claim* it finished. This applies the agent's diff to a
clean checkout and runs verification commands itself, so the report can show the
agent's claim next to CodeTrials' independent result.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from codetrials.git import WorktreeManager
from codetrials.git.repo import run_git
from codetrials.ingest.evaluate import evaluate_work_item
from codetrials.ingest.models import AgentWorkItem
from codetrials.ingest.store import IngestStore
from codetrials.runtime import CommandRunner


@dataclass(frozen=True, slots=True)
class VerifyCheck:
    name: str
    command: str
    passed: bool
    exit_code: int
    timed_out: bool


@dataclass(frozen=True, slots=True)
class VerifyWorkResult:
    work_item_id: str
    mode: str
    applied: bool
    checks: tuple[VerifyCheck, ...]
    independent_pass: bool
    claim: str
    note: str | None = None


def verify_work(
    store: IngestStore,
    work_item: AgentWorkItem,
    *,
    repo_root: Path,
    verify_commands: tuple[str, ...] = (),
    base_ref: str | None = None,
    timeout_seconds: int = 300,
) -> VerifyWorkResult:
    """Verify a work item; checkout-and-run when commands are given, else diff-only."""
    diff_path = store.work_dir(work_item.id) / "diff.patch"
    if not diff_path.is_file():
        raise ValueError(f"work item {work_item.id} has no diff to verify")

    if not verify_commands:
        evaluation = evaluate_work_item(store, work_item)
        result = VerifyWorkResult(
            work_item_id=work_item.id,
            mode="diff-only",
            applied=True,
            checks=(),
            independent_pass=evaluation.verdict != "block",
            claim="agent reported work complete",
            note=f"diff-level gate: {evaluation.verdict}",
        )
        _write(store, work_item, result)
        return result

    base = base_ref or work_item.base_ref or "HEAD"
    manager = WorktreeManager(repo_root)
    run_id = f"verify-{work_item.id}"
    worktree = manager.create(run_id, base)
    try:
        apply_result = run_git(
            worktree, "apply", "--whitespace=nowarn", str(diff_path.resolve())
        )
        applied = apply_result.returncode == 0
        checks: list[VerifyCheck] = []
        if applied:
            runner = CommandRunner()
            for index, command in enumerate(verify_commands, start=1):
                outcome = runner.run(command, cwd=worktree, timeout_seconds=timeout_seconds)
                checks.append(
                    VerifyCheck(
                        name=f"check-{index}",
                        command=command,
                        passed=outcome.succeeded,
                        exit_code=outcome.exit_code,
                        timed_out=outcome.timed_out,
                    )
                )
        note = None if applied else "diff did not apply cleanly to the base checkout"
        result = VerifyWorkResult(
            work_item_id=work_item.id,
            mode="checkout",
            applied=applied,
            checks=tuple(checks),
            independent_pass=applied and bool(checks) and all(c.passed for c in checks),
            claim="agent reported work complete",
            note=note,
        )
    finally:
        manager.cleanup(run_id)
    _write(store, work_item, result)
    return result


def _write(store: IngestStore, work_item: AgentWorkItem, result: VerifyWorkResult) -> None:
    path = store.work_dir(work_item.id) / "verification.json"
    path.write_text(json.dumps(asdict(result), indent=2), encoding="utf-8")
