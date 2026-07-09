# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 17: sensor benchmark suite, demo fixtures/pack, and pilot package."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.sensor.benchmark_suite import (
    BENCHMARK_SCENARIOS,
    render_report,
    run_benchmark,
)
from codetrials.sensor.common import find_forbidden_keys
from codetrials.sensor.demo_fixture import DEMO_SCENARIOS, build_demo_fixture
from codetrials.sensor.demo_pack import DEMO_FILES, generate_demo_pack
from codetrials.sensor.pilot import PILOT_FILES, build_pilot_package, build_pilot_report


def test_all_benchmarks_match() -> None:
    cases = run_benchmark("all")
    assert len(cases) == len(BENCHMARK_SCENARIOS)
    assert all(case.matched for case in cases), [c.scenario for c in cases if not c.matched]
    assert "match" in render_report(cases) or "MISS" in render_report(cases)


def test_benchmark_mvp_groups() -> None:
    for group in ("github-mvp", "mcp-mvp", "privacy-mvp", "replay-mvp"):
        cases = run_benchmark(group)
        assert cases
        assert all(case.matched for case in cases)


def test_demo_fixtures_generate_with_valid_proof() -> None:
    for scenario in DEMO_SCENARIOS:
        fixture = build_demo_fixture(scenario)
        assert fixture["proof_valid"] is True
        assert fixture["event_store_valid"] is True
        assert find_forbidden_keys(fixture["events"]) == []
        assert find_forbidden_keys(fixture["proof"]) == []


def test_privacy_rejection_scenario_rejects() -> None:
    fixture = build_demo_fixture("privacy-rejection")
    assert fixture["expected_privacy_rejected"] == 1


def test_demo_pack_generates_all_files(tmp_path: Path) -> None:
    out = generate_demo_pack("github-mcp-ci-agent-trace", tmp_path / "demo")
    for name in DEMO_FILES:
        assert (out / name).is_file(), name
    readme = (out / "README.md").read_text(encoding="utf-8").lower()
    assert "local demo" in readme
    for banned in ("revenue", "production telemetry"):
        assert banned not in readme
    # proof file present and source-free
    proof = json.loads((out / "17-sensor-proof.json").read_text(encoding="utf-8"))
    assert find_forbidden_keys(proof) == []


def test_pilot_package_generates_all_files(tmp_path: Path) -> None:
    out = build_pilot_package(tmp_path / "pilot")
    for name in PILOT_FILES:
        assert (out / name).is_file(), name
    one_pager = (out / "buyer-one-pager.md").read_text(encoding="utf-8").lower()
    assert "signed" in one_pager
    faq = (out / "security-review-faq.md").read_text(encoding="utf-8").lower()
    assert "source-free" in faq
    for banned in ("customers trust us", "fortune 500", "revenue"):
        assert banned not in one_pager


def test_pilot_report(tmp_path: Path) -> None:
    out = build_pilot_report(tmp_path / "report.html")
    assert out.is_file()
    assert "sensor report" in out.read_text(encoding="utf-8").lower()
