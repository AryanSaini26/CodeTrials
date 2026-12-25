"""Resource governance: CPU, memory, wall time, output, processes, and artifacts.

Aggregates per-command resource usage for a cell and compares it against the policy's
resource limits, reporting which limits were hit. Container backends enforce limits at the
runtime layer; the local-sim backend records simulated usage so the governance path is
always testable.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import cast

from codetrials.kernel.model import ExecutionResourceUsage
from codetrials.kernel.policy import ExecutionPolicy
from codetrials.kernel.store import load_artifact, save_artifact

RESOURCE_LIMITS: tuple[str, ...] = (
    "cpu_seconds",
    "wall_time_seconds",
    "memory_mb",
    "max_processes",
    "max_output_mb",
    "max_file_writes",
    "max_written_mb",
    "max_network_bytes",
    "max_artifact_mb",
)


def accumulate_usage(repo_root: Path, cell_id: str, usage: ExecutionResourceUsage) -> None:
    existing = load_artifact(repo_root, cell_id, "resource-usage.json")
    prior = cast("dict[str, object]", existing) if isinstance(existing, dict) else {}
    merged = {
        "cell_id": cell_id,
        "cpu_seconds": float(cast("float", prior.get("cpu_seconds", 0.0))) + usage.cpu_seconds,
        "wall_time_seconds": float(cast("float", prior.get("wall_time_seconds", 0.0)))
        + usage.wall_time_seconds,
        "memory_mb": max(float(cast("float", prior.get("memory_mb", 0.0))), usage.memory_mb),
        "max_processes": max(
            int(cast("int", prior.get("max_processes", 0))), usage.max_processes
        ),
        "output_mb": float(cast("float", prior.get("output_mb", 0.0))) + usage.output_mb,
        "file_writes": int(cast("int", prior.get("file_writes", 0))) + usage.file_writes,
        "network_bytes": int(cast("int", prior.get("network_bytes", 0))) + usage.network_bytes,
    }
    save_artifact(repo_root, cell_id, "resource-usage.json", merged)


@dataclass(frozen=True, slots=True)
class ResourceReport:
    cell_id: str
    usage: dict[str, float]
    limits: dict[str, int]
    limit_hits: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["limit_hits"] = list(self.limit_hits)
        return data


def check_limits(usage: dict[str, float], policy: ExecutionPolicy) -> list[str]:
    res = policy.resources
    hits: list[str] = []
    if usage.get("cpu_seconds", 0) > res.cpu_seconds:
        hits.append("cpu_seconds")
    if usage.get("wall_time_seconds", 0) > res.wall_time_seconds:
        hits.append("wall_time_seconds")
    if usage.get("memory_mb", 0) > res.memory_mb:
        hits.append("memory_mb")
    if usage.get("max_processes", 0) > res.max_processes:
        hits.append("max_processes")
    if usage.get("output_mb", 0) > res.max_output_mb:
        hits.append("max_output_mb")
    return hits


def build_resource_report(repo_root: Path, cell_id: str, policy: ExecutionPolicy) -> ResourceReport:
    raw = load_artifact(repo_root, cell_id, "resource-usage.json")
    usage: dict[str, float] = {}
    if isinstance(raw, dict):
        for key in ("cpu_seconds", "wall_time_seconds", "memory_mb", "max_processes",
                    "output_mb", "file_writes", "network_bytes"):
            value = cast("dict[str, object]", raw).get(key, 0)
            usage[key] = float(cast("float", value))
    res = policy.resources
    limits = {
        "cpu_seconds": res.cpu_seconds, "wall_time_seconds": res.wall_time_seconds,
        "memory_mb": res.memory_mb, "max_processes": res.max_processes,
        "max_output_mb": res.max_output_mb,
    }
    return ResourceReport(cell_id, usage, limits, tuple(check_limits(usage, policy)))


def explain_resource_report(report: ResourceReport) -> str:
    lines = [
        f"# Resource report for {report.cell_id}",
        "",
        "| Resource | Used | Limit |",
        "| --- | --- | --- |",
    ]
    for key, limit in report.limits.items():
        used = report.usage.get(key, 0)
        lines.append(f"| {key} | {used} | {limit} |")
    lines += [
        "",
        f"Limits hit: {', '.join(report.limit_hits) or 'none'}",
        "",
    ]
    return "\n".join(lines)
