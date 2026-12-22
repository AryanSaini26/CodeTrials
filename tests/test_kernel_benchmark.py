# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportArgumentType=false, reportOperatorIssue=false, reportIndexIssue=false
"""Tests for kernel benchmarks (Phase 28)."""

from __future__ import annotations

from unittest.mock import patch

from codetrials.kernel.benchmark import (
    BENCHMARK_METRICS,
    benchmark_attack_suite,
    benchmark_command,
    benchmark_report,
    benchmark_report_html,
    benchmark_startup,
)


def test_startup_skips_unavailable_backends() -> None:
    # The optional runtime may actually be installed on a developer machine.
    with patch("codetrials.kernel.backends.availability._which", return_value=None):
        results = {b.backend_id: b for b in benchmark_startup(
            ["local-sim", "gvisor-runsc", "firecracker-microvm"])}
    assert results["local-sim"].available
    assert results["local-sim"].startup_ms >= 0
    # Optional backends are skipped, not failed.
    assert results["gvisor-runsc"].available is False
    assert "skipped" in results["gvisor-runsc"].note


def test_command_benchmark() -> None:
    result = benchmark_command("python -m pytest")
    assert result["backend"] == "local-sim"
    assert float(result["command_runtime_ms"]) >= 0  # type: ignore[arg-type]


def test_attack_suite_benchmark() -> None:
    result = benchmark_attack_suite()
    assert result["packs"] >= 1
    assert 0.0 <= float(result["pass_rate"]) <= 1.0  # type: ignore[arg-type]


def test_report_shape_and_labels() -> None:
    report = benchmark_report(["local-sim"])
    assert "environment" in report
    assert "disclaimer" in report
    html = benchmark_report_html(report)
    assert "kernel benchmark" in html
    assert "simulation backend" in html


def test_metric_vocabulary() -> None:
    assert "backend_startup_ms" in BENCHMARK_METRICS
    assert "attack_suite_runtime_ms" in BENCHMARK_METRICS
