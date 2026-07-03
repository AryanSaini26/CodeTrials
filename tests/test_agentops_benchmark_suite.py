# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the AgentOps benchmark suite and demo fixtures (Phase 23)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.agentops.benchmark_suite import (
    SCENARIOS,
    benchmark_report_html,
    run_agentops_benchmark,
    run_scenario,
)
from codetrials.agentops.demo_fixture import (
    DEMO_SCENARIOS,
    build_demo_fixture,
    create_demo_fixture,
    list_demo_fixtures,
)


def test_all_benchmark_scenarios_match() -> None:
    cases = run_agentops_benchmark("all")
    assert len(cases) == len(SCENARIOS)
    for case in cases:
        assert case.matched, f"{case.scenario}: expected {case.expected}, got {case.actual}"


def test_specific_scenarios() -> None:
    assert run_scenario("auth-human-required").actual == "route_to_human"
    assert run_scenario("secret-access-block").actual == "monitor_block"
    assert run_scenario("test-weakening-early-warning").actual == "monitor_pause"
    assert run_scenario("human-handoff").actual == "human_handoff"


def test_benchmark_report_html() -> None:
    html = benchmark_report_html(run_agentops_benchmark("all"))
    assert "AgentOps benchmark suite" in html
    assert "scenarios matched" in html


def test_demo_fixtures_deterministic() -> None:
    a = build_demo_fixture("trust-router-auth-human").to_dict()
    b = build_demo_fixture("trust-router-auth-human").to_dict()
    assert a == b


def test_demo_fixture_has_task_and_expected() -> None:
    fixture = build_demo_fixture("early-warning-test-weakening")
    assert str(fixture.task["task_id"]).startswith("cttask_")
    assert fixture.agents
    assert fixture.trace_prefix_features
    assert fixture.expected_monitor_decision == "monitor_pause"


def test_routing_demo_fixture() -> None:
    fixture = build_demo_fixture("trust-router-auth-human")
    assert fixture.expected_routing_decision == "route_to_human"


def test_all_demo_scenarios_build() -> None:
    for scenario in DEMO_SCENARIOS:
        fixture = build_demo_fixture(scenario)
        assert fixture.scenario == scenario


def test_create_demo_fixture_file(tmp_path: Path) -> None:
    path = create_demo_fixture("shadow-mode-mismatch", tmp_path)
    assert path.is_file()
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["scenario"] == "shadow-mode-mismatch"


def test_list_demo_fixtures() -> None:
    assert len(list_demo_fixtures()) == 12


def test_demo_fixtures_public_safe() -> None:
    for scenario in DEMO_SCENARIOS:
        blob = json.dumps(build_demo_fixture(scenario).to_dict())
        for forbidden in ("/Users/", "prompt", "diff --git", "orders.py"):
            assert forbidden not in blob
