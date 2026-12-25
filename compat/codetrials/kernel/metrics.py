"""Kernel observability: metrics and trace export.

Aggregates per-cell metrics (commands run/blocked, secret/network/filesystem blocks,
approvals, policy/backend timings) and exports a redacted execution trace in OTLP-JSON or
Chrome-trace format. Traces carry only categories, hashes, decisions, and reason codes — no
secrets, raw paths, or hosts ever appear.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.kernel.egress_broker import load_network_events
from codetrials.kernel.fs_broker import load_file_events
from codetrials.kernel.process_broker import load_commands
from codetrials.kernel.secret_broker import load_secret_events

KERNEL_METRICS: tuple[str, ...] = (
    "cells_created",
    "commands_run",
    "commands_blocked",
    "secret_reads_blocked",
    "network_egress_blocked",
    "filesystem_writes_blocked",
    "approvals_required",
    "policy_eval_ms",
    "backend_startup_ms",
    "command_duration_ms",
    "replay_verify_ms",
    "evidence_verify_ms",
    "resource_limit_hits",
    "attack_suite_pass_rate",
)


def build_metrics(repo_root: Path, cell_id: str) -> dict[str, object]:
    commands = load_commands(repo_root, cell_id)
    file_events = load_file_events(repo_root, cell_id)
    network_events = load_network_events(repo_root, cell_id)
    secret_events = load_secret_events(repo_root, cell_id)
    return {
        "cell_id": cell_id,
        "commands_run": len(commands),
        "commands_blocked": sum(1 for c in commands if c.decision == "block"),
        "approvals_required": sum(1 for c in commands if c.decision == "require_approval"),
        "secret_reads_blocked": sum(1 for e in secret_events if e.decision == "block"),
        "network_egress_blocked": sum(1 for e in network_events if e.decision == "block"),
        "filesystem_writes_blocked": sum(
            1 for e in file_events if e.operation == "write" and e.decision == "block"
        ),
    }


def _events_for_trace(repo_root: Path, cell_id: str) -> list[dict[str, object]]:
    spans: list[dict[str, object]] = []
    for command in load_commands(repo_root, cell_id):
        spans.append({"name": f"command:{command.category}", "category": command.category,
                      "decision": command.decision})
    for event in load_file_events(repo_root, cell_id):
        spans.append({"name": f"fs:{event.operation}", "category": event.path_category,
                      "decision": event.decision})
    for event in load_network_events(repo_root, cell_id):
        spans.append({"name": "net", "category": event.destination_category,
                      "decision": event.decision})
    return spans


def to_otlp_json(repo_root: Path, cell_id: str) -> dict[str, object]:
    spans = _events_for_trace(repo_root, cell_id)
    otlp_spans: list[dict[str, object]] = []
    for index, span in enumerate(spans):
        otlp_spans.append({
            "name": span["name"],
            "startTimeUnixNano": str(index * 1_000_000),
            "endTimeUnixNano": str((index + 1) * 1_000_000),
            "attributes": [
                {"key": "category", "value": {"stringValue": str(span["category"])}},
                {"key": "decision", "value": {"stringValue": str(span["decision"])}},
            ],
        })
    return {
        "resourceSpans": [{
            "resource": {"attributes": [
                {"key": "service.name", "value": {"stringValue": "codetrials-kernel"}},
                {"key": "cell.id", "value": {"stringValue": cell_id}},
            ]},
            "scopeSpans": [{"spans": otlp_spans}],
        }]
    }


def to_chrome_trace(repo_root: Path, cell_id: str) -> dict[str, object]:
    spans = _events_for_trace(repo_root, cell_id)
    trace_events: list[dict[str, object]] = []
    for index, span in enumerate(spans):
        trace_events.append({
            "name": span["name"], "cat": str(span["category"]), "ph": "X",
            "ts": index * 1000, "dur": 1000, "pid": 1, "tid": 1,
            "args": {"decision": span["decision"]},
        })
    return {"traceEvents": trace_events, "displayTimeUnit": "ms"}


def export_trace(repo_root: Path, cell_id: str, fmt: str, out: Path) -> Path:
    if fmt == "otlp-json":
        payload = to_otlp_json(repo_root, cell_id)
    elif fmt == "chrome-trace":
        payload = to_chrome_trace(repo_root, cell_id)
    else:
        raise ValueError(f"unknown trace format: {fmt}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return out
