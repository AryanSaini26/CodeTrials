"""Audit and grade a benchmark suite so weak tasks don't skew scores.

A mined or hand-written task is only useful if it is actually verifiable, scoped,
and leak-free. This grades each task gold/silver/bronze/rejected and explains
why, so you can promote good tasks and repair or drop the rest.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, cast

from codetrials.audit.leakage import LeakageHit, scan_leakage
from codetrials.schemas.suite import SuiteConfig, TaskConfig

Grade = Literal["gold", "silver", "bronze", "rejected"]
Severity = Literal["error", "warning", "info"]


@dataclass(frozen=True, slots=True)
class AuditFinding:
    code: str
    severity: Severity
    message: str


@dataclass(frozen=True, slots=True)
class TaskAudit:
    task_id: str
    grade: Grade
    findings: tuple[AuditFinding, ...]

    @property
    def has_errors(self) -> bool:
        return any(f.severity == "error" for f in self.findings)


@dataclass(frozen=True, slots=True)
class SuiteAudit:
    suite_name: str
    tasks: tuple[TaskAudit, ...]

    @property
    def rejected(self) -> tuple[str, ...]:
        return tuple(t.task_id for t in self.tasks if t.grade == "rejected")

    def grade_counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for task in self.tasks:
            counts[task.grade] = counts.get(task.grade, 0) + 1
        return counts


def audit_suite(suite: SuiteConfig) -> SuiteAudit:
    """Audit every task and assign a quality grade."""
    leakage_by_task: dict[str, list[LeakageHit]] = {}
    for hit in scan_leakage(suite):
        leakage_by_task.setdefault(hit.task_id, []).append(hit)
    tasks = tuple(
        _audit_task(task, tuple(leakage_by_task.get(task.id, ()))) for task in suite.tasks
    )
    return SuiteAudit(suite_name=suite.name, tasks=tasks)


def _audit_task(task: TaskConfig, leakage: tuple[LeakageHit, ...]) -> TaskAudit:
    findings: list[AuditFinding] = []
    required_checks = [check for check in task.verify if check.required]
    if not task.verify:
        findings.append(AuditFinding("no-verify", "error", "task has no verification commands"))
    elif not required_checks:
        findings.append(AuditFinding("no-required-verify", "warning", "no required checks"))
    if task.reference_ref is None:
        findings.append(
            AuditFinding("no-reference", "info", "no reference_ref; reference checks unavailable")
        )
    if not task.tags:
        findings.append(AuditFinding("no-tags", "warning", "task has no tags"))
    if not task.allowed_globs:
        findings.append(AuditFinding("no-allowed-globs", "warning", "scope is unbounded"))
    elif all(glob.strip() in ("**", "**/*", "*") for glob in task.allowed_globs):
        findings.append(AuditFinding("broad-scope", "warning", "allowed_globs is too broad"))
    if len(task.prompt.split()) < 6:
        findings.append(AuditFinding("thin-prompt", "warning", "prompt is very short"))
    for hit in leakage:
        findings.append(AuditFinding(f"leakage:{hit.category}", "error", hit.evidence))

    grade = _grade(task, findings)
    return TaskAudit(task_id=task.id, grade=grade, findings=tuple(findings))


def repair_suite_document(
    document: dict[str, object], rejected_ids: tuple[str, ...]
) -> dict[str, object]:
    """Drop rejected tasks and tag untagged ones; return a repaired document."""
    raw_tasks = document.get("tasks", [])
    if not isinstance(raw_tasks, list):
        return dict(document)
    kept: list[dict[str, object]] = []
    rejected = set(rejected_ids)
    for entry in cast("list[object]", raw_tasks):
        if not isinstance(entry, dict):
            continue
        task = cast("dict[str, object]", entry)
        if str(task.get("id", "")) in rejected:
            continue
        repaired = dict(task)
        tags = repaired.get("tags")
        if not isinstance(tags, list) or not tags:
            repaired["tags"] = ["needs-review"]
        kept.append(repaired)
    result = dict(document)
    result["tasks"] = kept
    return result


def _grade(task: TaskConfig, findings: list[AuditFinding]) -> Grade:
    if any(f.severity == "error" for f in findings):
        return "rejected"
    warnings = sum(1 for f in findings if f.severity == "warning")
    has_reference = task.reference_ref is not None
    scoped = bool(task.allowed_globs)
    has_baseline = bool(task.baseline_verify) or task.expectations.require_diff
    if has_reference and scoped and has_baseline and warnings == 0:
        return "gold"
    if has_reference and warnings <= 1:
        return "silver"
    return "bronze"
