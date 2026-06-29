"""Tests for the remediation benchmark suite (Phase 30)."""

from __future__ import annotations

from codetrials.remediation.benchmark import (
    BENCHMARK_SUITES,
    benchmark_report_html,
    run_benchmark,
)


def test_dependency_suite() -> None:
    cases = run_benchmark("dependency-mvp")
    assert cases
    assert all(c.finding_type == "dependency" for c in cases)
    assert all(c.patch_verified for c in cases)


def test_code_suite_includes_adversarial_control() -> None:
    cases = run_benchmark("code-vuln-mvp")
    assert any(c.unsafe_patch_blocked for c in cases)
    verified = [c for c in cases if c.patch_verified]
    assert len(verified) >= 4


def test_all_suite() -> None:
    cases = run_benchmark("all")
    assert len(cases) >= 6


def test_report_is_labeled_local() -> None:
    html = benchmark_report_html("all", run_benchmark("all"))
    assert "local fixtures" in html
    assert "not a claim about real-world performance" in html


def test_results_public_safe() -> None:
    cases = run_benchmark("all")
    blob = str([c.to_dict() for c in cases])
    assert "SELECT" not in blob
    assert "/home/" not in blob


def test_suites_named() -> None:
    assert set(BENCHMARK_SUITES) == {"dependency-mvp", "code-vuln-mvp", "all"}
