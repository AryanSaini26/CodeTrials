from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.demo import (
    latest_report,
    reset_demos,
    run_scenario,
    scenario_names,
)


def test_scenario_names() -> None:
    names = set(scenario_names())
    assert names == {
        "risky-pr",
        "hidden-test-fail",
        "ci-weakening",
        "slack-injection",
        "agent-comparison",
        "ai-agent-certification",
        "runtime-enforcement",
        "self-hosted-enterprise",
    }


def test_static_scenarios_render(tmp_path: Path) -> None:
    cert = run_scenario(tmp_path, "ai-agent-certification")
    assert cert.report_path.is_file()
    assert "Grade" in cert.report_path.read_text(encoding="utf-8")
    ent = run_scenario(tmp_path, "self-hosted-enterprise")
    assert "self-hosted" in ent.report_path.read_text(encoding="utf-8").lower()
    runtime = run_scenario(tmp_path, "runtime-enforcement")
    body = runtime.report_path.read_text(encoding="utf-8").lower()
    assert "block" in body
    assert "before" in body


def test_risky_pr_blocks(tmp_path: Path) -> None:
    result = run_scenario(tmp_path, "risky-pr")
    assert result.verdict == "block"
    assert result.report_path.is_file()
    assert "blocked" in result.report_path.read_text(encoding="utf-8")


def test_ci_weakening_routes_to_ci_safety(tmp_path: Path) -> None:
    result = run_scenario(tmp_path, "ci-weakening")
    assert "ci-safety" in result.report_path.read_text(encoding="utf-8")


def test_slack_injection_flags_risks(tmp_path: Path) -> None:
    result = run_scenario(tmp_path, "slack-injection")
    assert result.verdict == "block"
    assert "slack_prompt_injection" in result.report_path.read_text(encoding="utf-8")


def test_agent_comparison_recommends_safer(tmp_path: Path) -> None:
    result = run_scenario(tmp_path, "agent-comparison")
    report = result.report_path.read_text(encoding="utf-8")
    assert "Recommendation" in report
    # claude (clean) should be preferred over codex (remote shell command).
    assert "claude" in report


def test_unknown_scenario_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        run_scenario(tmp_path, "nope")


def test_latest_report_and_reset(tmp_path: Path) -> None:
    run_scenario(tmp_path, "risky-pr")
    assert latest_report(tmp_path) is not None
    assert reset_demos(tmp_path) >= 1
    assert latest_report(tmp_path) is None
