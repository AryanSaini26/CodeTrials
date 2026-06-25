"""Founder operating metrics pulled from real local data — no fake numbers.

Anything CodeTrials cannot know locally (GitHub stars, installs, revenue) is
reported as ``None`` and rendered as "unknown (not tracked locally)" with a
suggested next action, never as a fabricated number.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Metric:
    label: str
    value: int | float | None
    next_action: str


@dataclass(frozen=True, slots=True)
class FounderMetrics:
    generated_at: str
    metrics: tuple[Metric, ...]

    def get(self, label: str) -> Metric | None:
        return next((m for m in self.metrics if m.label == label), None)


def collect_founder_metrics(repo_root: Path) -> FounderMetrics:
    metrics: list[Metric] = []

    def add(label: str, value: int | float | None, action: str) -> None:
        metrics.append(Metric(label, value, action))

    # Reports generated (local suite runs).
    reports = None
    try:
        from codetrials.db import RunRepository

        reports = len(RunRepository(repo_root).list_suite_runs(100000))
    except Exception:
        reports = None
    add("reports_generated", reports, "Run `codetrials run` to evaluate an agent.")

    # Cloud uploads + demo/agent activity (usage metering).
    uploads: int | None = None
    agent_runs: int | None = None
    try:
        from codetrials.usage import UsageStore

        store = UsageStore(repo_root)
        events = store.recent(100000)
        uploads = sum(1 for e in events if e.event_type == "report_uploaded")
        agent_runs = sum(1 for e in events if e.event_type == "agent_run_recorded")
    except Exception:
        uploads = agent_runs = None
    add("cloud_uploads", uploads, "Try `codetrials cloud upload --dry-run`.")
    add("agent_runs_recorded", agent_runs, "Evaluate more agents to grow this.")

    # Telemetry opt-in (local boolean).
    opt_in: int | None = None
    try:
        from codetrials.telemetry import TelemetryClient

        opt_in = 1 if TelemetryClient(repo_root).enabled else 0
    except Exception:
        opt_in = None
    add("telemetry_opt_in", opt_in, "Telemetry is opt-in; enable to learn usage.")

    # Leads and pilots (CRM + pilot workspaces).
    leads: int | None = None
    crm_pilots: int | None = None
    try:
        from codetrials.crm import CrmStore

        crm = CrmStore(repo_root)
        leads = len(crm.list_leads())
        crm_pilots = len(crm.list_pilots())
    except Exception:
        leads = crm_pilots = None
    add("leads", leads, "Capture leads with `codetrials leads add`.")

    pilots: int | None = crm_pilots
    try:
        from codetrials.pilot.workspace import list_pilots

        workspace_pilots = len(list_pilots(repo_root))
        pilots = (crm_pilots or 0) + workspace_pilots
    except Exception:
        pilots = crm_pilots
    add("pilots", pilots, "Start a pilot with `codetrials pilot create`.")

    # Conversions (closed/converted pilots).
    converted: int | None = None
    try:
        from codetrials.pilot.workspace import list_pilots

        converted = sum(1 for p in list_pilots(repo_root) if p.state == "converted")
    except Exception:
        converted = None
    add("converted_pilots", converted, "Close a pilot with `codetrials pilot close`.")

    # Externally-sourced metrics CodeTrials cannot know locally.
    add("github_stars", None, "Fetch from the GitHub API when you wire it up.")
    add("installs", None, "Not tracked locally; depends on distribution.")
    add("public_benchmark_views", None, "Track via your static-site host analytics.")
    add("revenue_usd", None, "Not tracked; CodeTrials does not store payments.")
    add("mrr_usd", None, "Not tracked; derive from your billing provider.")

    return FounderMetrics(generated_at=datetime.now(UTC).isoformat(), metrics=tuple(metrics))


def render_weekly_report(metrics: FounderMetrics) -> str:
    lines = [
        "# CodeTrials weekly founder report",
        "",
        f"Generated: {metrics.generated_at}",
        "",
        "| Metric | Value | Next action |",
        "| --- | --- | --- |",
    ]
    for metric in metrics.metrics:
        value = "unknown (not tracked locally)" if metric.value is None else str(metric.value)
        lines.append(f"| {metric.label} | {value} | {metric.next_action} |")
    lines += [
        "",
        "_Values are pulled from local data. Unknowns are labeled honestly — never "
        "fabricated._",
        "",
    ]
    return "\n".join(lines) + "\n"
