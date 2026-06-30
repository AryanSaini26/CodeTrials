"""Tests for the release benchmark suite (Phase 28)."""

from __future__ import annotations

import json

from codetrials.release_assurance.benchmark import (
    RELEASE_SUITES,
    release_benchmark_report_html,
    run_release_benchmark,
)


def test_suites() -> None:
    assert "all" in RELEASE_SUITES
    assert "ai-release-mvp" in RELEASE_SUITES


def test_all_scenarios_present() -> None:
    cases = run_release_benchmark("all")
    scenarios = {c.scenario for c in cases}
    for expected in ("safe-docs-release", "ai-payment-change-canary-required",
                     "missing-acv-blocked", "post-release-error-spike-rollback",
                     "monitor-pack-missing-blocked"):
        assert expected in scenarios


def test_scenarios_reach_expected_decisions() -> None:
    cases = {c.scenario: c for c in run_release_benchmark("all")}
    assert cases["safe-docs-release"].expected_class == "allowed"
    assert cases["missing-acv-blocked"].matched is True
    assert cases["post-release-error-spike-rollback"].matched is True
    assert cases["monitor-pack-missing-blocked"].matched is True
    # The whole suite should be internally consistent.
    assert all(c.matched for c in cases.values())


def test_report_honest_and_public_safe() -> None:
    cases = run_release_benchmark("all")
    html = release_benchmark_report_html("all", cases)
    assert "local fixtures" in html
    assert "not a claim" in html
    for forbidden in ("/users/", "https://", "username"):
        assert forbidden not in html
    blob = json.dumps([c.to_dict() for c in cases])
    assert "pr_body" not in blob
