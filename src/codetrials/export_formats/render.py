"""Render a suite run into enterprise export formats (all redacted)."""

from __future__ import annotations

import csv
import io
import json
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from codetrials.db import RunRepository
from codetrials.risk import scan_and_redact

EXPORT_FORMATS = ("sarif", "junit", "csv", "splunk-hec", "datadog-event")

_SECURITY_CATEGORIES = frozenset(
    {
        "secret_detected",
        "insecure_code",
        "auth_code_change",
        "payment_code_change",
        "infra_change",
        "dangerous_command",
        "ci_workflow_change",
        "public_pass_hidden_fail",
    }
)

_SARIF_LEVEL = {"critical": "error", "high": "error", "medium": "warning", "low": "note"}


@dataclass(frozen=True, slots=True)
class _Row:
    agent: str
    task_id: str
    status: str
    final_score: float
    category: str
    severity: str
    message: str


def _rows(history: RunRepository, suite_run_id: str) -> list[_Row]:
    rows: list[_Row] = []
    for run in history.list_agent_runs(suite_run_id):
        findings = history.list_findings(run.id)
        if not findings:
            rows.append(_Row(run.agent_name, run.task_id, run.status, run.final_score, "", "", ""))
        for finding in findings:
            rows.append(
                _Row(
                    run.agent_name, run.task_id, run.status, run.final_score,
                    finding.category, finding.severity,
                    scan_and_redact(finding.message, "finding.txt").text,
                )
            )
    return rows


def render_sarif(history: RunRepository, suite_run_id: str) -> str:
    results: list[dict[str, object]] = []
    for run in history.list_agent_runs(suite_run_id):
        for finding in history.list_findings(run.id):
            if finding.category not in _SECURITY_CATEGORIES:
                continue
            results.append(
                {
                    "ruleId": finding.category,
                    "level": _SARIF_LEVEL.get(finding.severity, "warning"),
                    "message": {
                        "text": scan_and_redact(finding.message, "finding.txt").text
                    },
                    "properties": {"agent": run.agent_name, "task_id": run.task_id},
                }
            )
    rules: list[object] = []
    doc: dict[str, object] = {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [
            {
                "tool": {"driver": {"name": "CodeTrials", "rules": rules}},
                "results": results,
            }
        ],
    }
    return json.dumps(doc, indent=2)


def render_junit(history: RunRepository, suite_run_id: str) -> str:
    suite = history.get_suite_run(suite_run_id)
    runs = history.list_agent_runs(suite_run_id)
    failures = sum(1 for r in runs if r.status != "passed")
    testsuite = ET.Element(
        "testsuite",
        {
            "name": suite.suite_name if suite else "codetrials",
            "tests": str(len(runs)),
            "failures": str(failures),
        },
    )
    for run in runs:
        case = ET.SubElement(
            testsuite,
            "testcase",
            {
                "classname": run.agent_name,
                "name": run.task_id,
                "time": f"{run.duration_ms / 1000:.3f}",
            },
        )
        if run.status != "passed":
            failure = ET.SubElement(
                case, "failure", {"type": run.status, "message": f"status={run.status}"}
            )
            categories = ", ".join(f.category for f in history.list_findings(run.id))
            failure.text = scan_and_redact(categories, "junit.txt").text or run.status
    return ET.tostring(testsuite, encoding="unicode")


def render_csv(history: RunRepository, suite_run_id: str) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["agent", "task_id", "status", "final_score", "category", "severity"])
    for row in _rows(history, suite_run_id):
        writer.writerow(
            [row.agent, row.task_id, row.status, f"{row.final_score:.2f}",
             row.category, row.severity]
        )
    return buffer.getvalue()


def render_splunk_hec(history: RunRepository, suite_run_id: str) -> str:
    lines: list[str] = []
    for row in _rows(history, suite_run_id):
        event = {
            "sourcetype": "codetrials",
            "event": {
                "agent": row.agent,
                "task_id": row.task_id,
                "status": row.status,
                "final_score": row.final_score,
                "category": row.category,
                "severity": row.severity,
            },
        }
        lines.append(json.dumps(event))
    return "\n".join(lines) + ("\n" if lines else "")


def render_datadog_events(history: RunRepository, suite_run_id: str) -> str:
    events: list[dict[str, object]] = []
    for row in _rows(history, suite_run_id):
        if not row.category:
            continue
        events.append(
            {
                "title": f"CodeTrials finding: {row.category}",
                "text": f"agent={row.agent} task={row.task_id} severity={row.severity}",
                "alert_type": "warning" if row.severity in ("high", "critical") else "info",
                "tags": [f"agent:{row.agent}", f"category:{row.category}"],
            }
        )
    return json.dumps(events, indent=2)


def render_suite_export(history: RunRepository, suite_run_id: str, fmt: str) -> str:
    if fmt == "sarif":
        return render_sarif(history, suite_run_id)
    if fmt == "junit":
        return render_junit(history, suite_run_id)
    if fmt == "csv":
        return render_csv(history, suite_run_id)
    if fmt == "splunk-hec":
        return render_splunk_hec(history, suite_run_id)
    if fmt == "datadog-event":
        return render_datadog_events(history, suite_run_id)
    raise ValueError(f"unknown format {fmt!r}; choose one of: {', '.join(EXPORT_FORMATS)}")
