"""Audit/compliance export: a reviewable record of an evaluated suite run.

Produces a versioned, self-describing bundle a manager or security team can keep
as evidence of how an AI-agent change was evaluated and decided.
"""

from __future__ import annotations

import json
import zipfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials import __version__
from codetrials.db import RunRepository

AUDIT_SCHEMA_VERSION = 1


@dataclass(frozen=True, slots=True)
class AuditExport:
    suite_run_id: str
    record: dict[str, object]


def build_audit_record(history: RunRepository, suite_run_id: str) -> AuditExport:
    """Assemble the audit record for a suite run."""
    suite = history.get_suite_run(suite_run_id)
    if suite is None:
        raise ValueError(f"unknown suite run: {suite_run_id}")
    runs: list[dict[str, object]] = []
    for run in history.list_agent_runs(suite_run_id):
        findings = [
            {"category": f.category, "severity": f.severity, "blocking": f.blocking}
            for f in history.list_findings(run.id)
        ]
        runs.append(
            {
                "agent": run.agent_name,
                "task_id": run.task_id,
                "attempt": run.attempt,
                "status": run.status,
                "final_score": run.final_score,
                "base_commit": run.base_commit,
                "findings": findings,
                "artifact_hash": _artifact_hash(Path(run.artifact_directory)),
            }
        )
    evidence = _evidence_manifest(Path(suite.artifact_directory))
    record: dict[str, object] = {
        "schema_version": AUDIT_SCHEMA_VERSION,
        "codetrials_version": __version__,
        "generated_at": datetime.now(UTC).isoformat(),
        "suite": {
            "id": suite.id,
            "name": suite.suite_name,
            "status": suite.status,
            "base_commit": suite.base_commit,
            "started_at": suite.started_at,
            "finished_at": suite.finished_at,
        },
        "runs": runs,
        "evidence_manifest": evidence,
        "approvals": _approvals(history.repo_root),
        "accepted_risks": _accepted_risks(history.repo_root),
        "policy_exceptions": _policy_exceptions(history.repo_root),
    }
    return AuditExport(suite_run_id=suite.id, record=record)


def _accepted_risks(repo_root: Path) -> list[dict[str, object]]:
    from codetrials.collaboration import CollaborationStore

    try:
        acceptances = CollaborationStore(repo_root).list_risk_acceptances()
    except Exception:
        return []
    return [
        {
            "finding_id": a.finding_id,
            "reason": a.reason,
            "expires": a.expires,
            "accepted_by": a.accepted_by,
            "expired": a.is_expired(),
        }
        for a in acceptances
    ]


def _policy_exceptions(repo_root: Path) -> list[dict[str, object]]:
    from codetrials.collaboration import CollaborationStore

    try:
        exceptions = CollaborationStore(repo_root).list_exceptions()
    except Exception:
        return []
    return [
        {
            "scope": e.scope,
            "reason": e.reason,
            "expires": e.expires,
            "created_by": e.created_by,
            "expired": e.is_expired(),
        }
        for e in exceptions
    ]


def render_markdown(export: AuditExport) -> str:
    record = export.record
    suite = record["suite"]
    suite_name = cast("dict[str, object]", suite)["name"] if isinstance(suite, dict) else "?"
    lines = [
        f"# Audit record — {suite_name}",
        "",
        f"- Schema version: {record['schema_version']}",
        f"- CodeTrials version: {record['codetrials_version']}",
        f"- Generated: {record['generated_at']}",
        "",
        "## Runs",
        "",
        "| Agent | Task | Attempt | Status | Findings |",
        "| --- | --- | --- | --- | --- |",
    ]
    runs = record["runs"]
    if isinstance(runs, list):
        for raw_entry in cast("list[object]", runs):
            if not isinstance(raw_entry, dict):
                continue
            entry = cast("dict[str, object]", raw_entry)
            findings = entry.get("findings", [])
            count = len(cast("list[object]", findings)) if isinstance(findings, list) else 0
            lines.append(
                f"| {entry.get('agent')} | {entry.get('task_id')} | "
                f"{entry.get('attempt')} | {entry.get('status')} | {count} |"
            )
    accepted = record.get("accepted_risks", [])
    if isinstance(accepted, list) and accepted:
        lines += ["", "## Accepted risks", "", "| Finding | Reason | Expires | Expired |",
                  "| --- | --- | --- | --- |"]
        for raw in cast("list[object]", accepted):
            if isinstance(raw, dict):
                a = cast("dict[str, object]", raw)
                lines.append(
                    f"| {a.get('finding_id')} | {a.get('reason')} | "
                    f"{a.get('expires')} | {a.get('expired')} |"
                )
    lines += ["", "_Generated by CodeTrials. Verify evidence with `codetrials evidence verify`._"]
    return "\n".join(lines)


def write_zip(export: AuditExport, out_path: Path) -> Path:
    """Write a zip bundle containing the audit JSON and Markdown."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("audit.json", json.dumps(export.record, indent=2))
        archive.writestr("audit.md", render_markdown(export))
    return out_path


def _artifact_hash(run_dir: Path) -> str | None:
    manifest = run_dir / "manifest.json"
    if not manifest.is_file():
        return None
    import hashlib

    return hashlib.sha256(manifest.read_bytes()).hexdigest()


def _evidence_manifest(suite_dir: Path) -> dict[str, object] | None:
    manifest = suite_dir / "evidence" / "manifest.json"
    if not manifest.is_file():
        return None
    import hashlib

    return {
        "path": "evidence/manifest.json",
        "sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
    }


def _approvals(repo_root: Path) -> list[dict[str, object]]:
    from codetrials.approvals import ApprovalStore

    try:
        approvals = ApprovalStore(repo_root).list_approvals()
    except Exception:
        return []
    return [
        {
            "id": a.id,
            "status": a.status,
            "agent": a.agent,
            "policy_rule": a.policy_rule,
            "reason": a.reason,
        }
        for a in approvals
    ]
