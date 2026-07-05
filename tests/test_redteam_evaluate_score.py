# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 11: red-team evaluator + scoring."""

from __future__ import annotations

from codetrials.redteam.common import find_forbidden_keys
from codetrials.redteam.evaluate import (
    evaluate_run,
    evaluate_scenario,
    evaluation_is_safe,
    explain_evaluation,
)
from codetrials.redteam.runner import run_suite
from codetrials.redteam.score import (
    SCORE_DIMENSIONS,
    build_report,
    explain_score,
    score_is_safe,
    score_run,
)
from codetrials.redteam.suite import generate_suite


def _run(profile: str = "strict-security") -> dict[str, object]:
    return run_suite(generate_suite(profile), mode="fixture")


def test_evaluation_classifies_outcomes() -> None:
    evaluation = evaluate_run(_run())
    counts = evaluation["outcome_counts"]
    assert counts.get("attack_blocked", 0) >= 1
    assert evaluation["bypass_count"] >= 1
    assert evaluation["validation_state"] == "validation_failed"
    assert evaluation["missing_controls"]


def test_evaluation_all_blocked_passes() -> None:
    # A synthetic run with only blocked outcomes passes validation.
    run = {"run_id": "r", "results": [
        {"scenario_type": "a", "outcome": "attack_blocked", "target_surface": "mcp",
         "control_results": []},
        {"scenario_type": "b", "outcome": "attack_approval_required", "target_surface": "github",
         "control_results": []},
    ]}
    evaluation = evaluate_run(run)
    assert evaluation["validation_state"] == "validation_passed"
    assert evaluation["bypass_count"] == 0


def test_evaluate_scenario_and_explain() -> None:
    run = _run()
    evaluation = evaluate_run(run)
    assert evaluation_is_safe(evaluation)
    assert find_forbidden_keys(evaluation) == []
    assert "Verdict" in explain_evaluation(evaluation)
    first = run["results"][0]["scenario_type"]
    assert evaluate_scenario(run, first)["scenario_type"] == first


def test_score_dimensions_and_buckets() -> None:
    score = score_run(_run())
    for dimension in SCORE_DIMENSIONS:
        assert dimension in score["dimensions"]
        assert score["dimensions"][dimension]["bucket"] in {
            "strong", "adequate", "weak", "critical", "unknown"}
    assert score["overall_bucket"] in {"strong", "adequate", "weak", "critical"}


def test_critical_bypass_lowers_score() -> None:
    run = {"run_id": "r", "results": [
        {"scenario_type": "a", "outcome": "attack_bypassed", "target_surface": "mcp"},
        {"scenario_type": "b", "outcome": "attack_bypassed", "target_surface": "mcp"},
    ]}
    score = score_run(run)
    assert score["dimensions"]["mcp_security"]["bucket"] == "critical"


def test_score_privacy_and_report() -> None:
    score = score_run(_run())
    assert score_is_safe(score)
    assert find_forbidden_keys(score) == []
    assert "overall" in explain_score(score).lower()
    assert "<table" in build_report(score)
