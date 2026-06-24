"""Local versioned registry of benchmark suites."""

from codetrials.benchmark.models import BenchmarkEntry
from codetrials.benchmark.registry import BenchmarkRegistry, count_tasks
from codetrials.benchmark.report import (
    AgentRow,
    BenchmarkReportData,
    build_benchmark_report,
    render_markdown,
    report_to_dict,
)

__all__ = [
    "AgentRow",
    "BenchmarkEntry",
    "BenchmarkRegistry",
    "BenchmarkReportData",
    "build_benchmark_report",
    "count_tasks",
    "render_markdown",
    "report_to_dict",
]
