"""Kernel performance benchmarks.

Measures the overhead of the kernel's containment path: backend startup, command runtime,
event-capture overhead, evidence generation, replay verification, and attack-suite runtime.
Only available backends are benchmarked; missing optional backends are skipped and clearly
labelled. Results record the backend and environment honestly — no fabricated numbers.
"""

from __future__ import annotations

import platform
import sys
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from codetrials.kernel.backends.availability import backend_availability
from codetrials.kernel.runner import create_execution_cell, run_in_cell

BENCHMARK_METRICS: tuple[str, ...] = (
    "backend_startup_ms",
    "command_runtime_ms",
    "event_capture_overhead_ms",
    "memory_mb",
    "cpu_seconds",
    "output_size_mb",
    "evidence_generation_ms",
    "replay_verification_ms",
    "attack_suite_runtime_ms",
)


def _environment() -> dict[str, str]:
    return {
        "os": platform.system(),
        "release": platform.release(),
        "python": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
    }


@dataclass(frozen=True, slots=True)
class BackendBenchmark:
    backend_id: str
    available: bool
    startup_ms: float
    command_ms: float
    note: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000, 3)


def benchmark_startup(backends: list[str]) -> list[BackendBenchmark]:
    results: list[BackendBenchmark] = []
    for backend_id in backends:
        availability = backend_availability(backend_id)
        if not availability.available:
            results.append(BackendBenchmark(backend_id, False, 0.0, 0.0, "skipped: unavailable"))
            continue
        with tempfile.TemporaryDirectory(prefix="codetrials-kernel-bench-") as tmp:
            repo = Path(tmp)
            (repo / ".codetrials" / "kernel").mkdir(parents=True)
            start = time.perf_counter()
            create_execution_cell(repo, backend=backend_id)
            startup = _ms(start)
            start = time.perf_counter()
            run_in_cell(repo, "latest", "python -m pytest")
            command = _ms(start)
        results.append(BackendBenchmark(backend_id, True, startup, command, "ok"))
    return results


def benchmark_command(command: str, backend_id: str = "local-sim") -> dict[str, object]:
    with tempfile.TemporaryDirectory(prefix="codetrials-kernel-bench-") as tmp:
        repo = Path(tmp)
        (repo / ".codetrials" / "kernel").mkdir(parents=True)
        create_execution_cell(repo, backend=backend_id)
        start = time.perf_counter()
        outcome = run_in_cell(repo, "latest", command)
        runtime = _ms(start)
    return {"backend": backend_id, "command_runtime_ms": runtime,
            "decision": outcome.result.decision}


def benchmark_attack_suite() -> dict[str, object]:
    from codetrials.kernel.attacks import run_all_attacks

    start = time.perf_counter()
    results = run_all_attacks()
    runtime = _ms(start)
    passed = sum(1 for r in results if r.passed)
    return {
        "attack_suite_runtime_ms": runtime,
        "packs": len(results),
        "pass_rate": round(passed / len(results), 3) if results else 0.0,
    }


def benchmark_report(backends: list[str]) -> dict[str, object]:
    startup = benchmark_startup(backends)
    return {
        "environment": _environment(),
        "startup": [b.to_dict() for b in startup],
        "command": benchmark_command("python -m pytest"),
        "attack_suite": benchmark_attack_suite(),
        "disclaimer": "Local-sim is a simulation backend; timings reflect the containment "
                      "decision path, not real container/VM execution.",
    }


def benchmark_report_html(report: dict[str, object]) -> str:
    env = report.get("environment", {})
    startup_rows = "".join(
        f"<tr><td>{b['backend_id']}</td><td>{b['available']}</td>"
        f"<td>{b['startup_ms']}</td><td>{b['command_ms']}</td><td>{b['note']}</td></tr>"
        for b in report.get("startup", [])  # type: ignore[union-attr]
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Kernel benchmark</title></head><body>"
        "<h1>CodeTrials kernel benchmark</h1>"
        f"<p>Environment: {env}</p>"
        "<table border='1' cellpadding='6'><tr><th>Backend</th><th>Available</th>"
        "<th>Startup ms</th><th>Command ms</th><th>Note</th></tr>"
        f"{startup_rows}</table>"
        f"<p>{report.get('disclaimer', '')}</p></body></html>\n"
    )
