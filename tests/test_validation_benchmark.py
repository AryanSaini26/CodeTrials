"""Tests for the validation benchmark suite (Phase 30)."""

from __future__ import annotations

from codetrials.validation.benchmark import (
    VALIDATION_SUITES,
    run_validation_benchmark,
    validation_benchmark_report_html,
)


def test_suites_listed() -> None:
    assert "all" in VALIDATION_SUITES
    assert "access-control-mvp" in VALIDATION_SUITES


def test_access_control_suite_reproduces_idor() -> None:
    cases = run_validation_benchmark("access-control-mvp")
    assert cases
    idor = next(c for c in cases if c.category == "idor")
    assert idor.scenarios_run >= 1
    assert idor.proof_verified is True


def test_all_suite_runs_and_proofs_verify() -> None:
    cases = run_validation_benchmark("all")
    assert len(cases) >= 5
    assert all(c.proof_verified for c in cases)
    assert all(c.twin_backend == "local-sim" for c in cases)


def test_report_is_honest_and_public_safe() -> None:
    cases = run_validation_benchmark("access-control-mvp")
    html = validation_benchmark_report_html("access-control-mvp", cases)
    assert "local fixtures" in html
    assert "not a claim" in html
    assert "/users/" not in html
