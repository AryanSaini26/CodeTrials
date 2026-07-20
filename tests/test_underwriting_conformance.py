"""Phase 13: underwriting conformance, adversarial, recovery, and privacy suites."""

from __future__ import annotations

from codetrials.underwriting import (
    ADVERSARIAL_SCENARIOS,
    CONFORMANCE_SCENARIOS,
    PRIVACY_SCENARIOS,
    RECOVERY_SCENARIOS,
    RELIABILITY_SCENARIOS,
    assert_underwriting_public_artifact,
    build_reliability_metrics,
    evaluate_underwriting_privacy_boundary,
    run_underwriting_conformance,
    underwriting_test_scenarios,
)


def test_phase_13_scenario_catalog_covers_required_cases() -> None:
    scenarios = underwriting_test_scenarios()
    by_id = {scenario.scenario_id: scenario for scenario in scenarios}

    assert set(CONFORMANCE_SCENARIOS) <= set(by_id)
    assert set(ADVERSARIAL_SCENARIOS) <= set(by_id)
    assert set(RELIABILITY_SCENARIOS) <= set(by_id)
    assert set(RECOVERY_SCENARIOS) <= set(by_id)
    assert set(PRIVACY_SCENARIOS) <= set(by_id)
    assert by_id["complete-submission"].expected_outcome == "passed"
    assert by_id["fake-testing-record"].expected_outcome == "blocked"
    assert by_id["participant-deletion"].expected_outcome == "recovered"
    assert by_id["regulated-activity-overclaim-blocked"].expected_outcome == "blocked"


def test_conformance_runner_summarizes_all_expected_outcomes() -> None:
    report = run_underwriting_conformance("all")

    assert report.failure_count == 0
    assert report.all_expected_outcomes_met is True
    assert report.scenario_counts["conformance"] == len(CONFORMANCE_SCENARIOS)
    assert report.scenario_counts["adversarial"] == len(ADVERSARIAL_SCENARIOS)
    assert report.scenario_counts["reliability"] == len(RELIABILITY_SCENARIOS)
    assert report.scenario_counts["recovery"] == len(RECOVERY_SCENARIOS)
    assert report.scenario_counts["privacy"] == len(PRIVACY_SCENARIOS)
    assert report.block_count == len(ADVERSARIAL_SCENARIOS) + sum(
        1 for scenario in PRIVACY_SCENARIOS if scenario.endswith("-blocked")
    )
    assert report.recovery_count == len(RECOVERY_SCENARIOS)
    assert report.privacy_scenarios_checked == len(PRIVACY_SCENARIOS)
    assert_underwriting_public_artifact(report.to_public_dict(), source="conformance-report-test")


def test_conformance_runner_filters_by_category_and_scenario() -> None:
    adversarial = run_underwriting_conformance("adversarial")
    one = run_underwriting_conformance("claims-evidence-package")
    missing = run_underwriting_conformance("missing-scenario")

    assert adversarial.scenario_counts == {"adversarial": len(ADVERSARIAL_SCENARIOS)}
    assert adversarial.block_count == len(ADVERSARIAL_SCENARIOS)
    assert one.scenario_counts == {"conformance": 1}
    assert one.results[0]["scenario_id"] == "claims-evidence-package"
    assert missing.scenario_counts == {}
    assert missing.failure_count == 0
    assert missing.all_expected_outcomes_met is True


def test_reliability_metrics_are_stable_and_deterministic() -> None:
    metrics = build_reliability_metrics(["submission-processing", "appetite-evaluation"])

    assert [metric.scenario_id for metric in metrics] == [
        "submission-processing",
        "appetite-evaluation",
    ]
    assert all(metric.attempts == 3 for metric in metrics)
    assert all(metric.pass_count == 3 for metric in metrics)
    assert all(metric.fail_count == 0 for metric in metrics)
    assert all(metric.duration_variance_bucket == "low" for metric in metrics)
    assert all(metric.stable for metric in metrics)


def test_recovery_scenarios_require_recovery_and_match() -> None:
    report = run_underwriting_conformance("recovery")

    assert report.recovery_count == len(RECOVERY_SCENARIOS)
    assert all(result["recovery_required"] is True for result in report.results)
    assert all(result["matched_expectation"] is True for result in report.results)


def test_privacy_boundary_blocks_private_and_regulated_payloads() -> None:
    allowed = evaluate_underwriting_privacy_boundary(
        {"schema_version": "4.7", "recommendation": "refer_to_underwriter"}
    )
    private = evaluate_underwriting_privacy_boundary({"email": "private@example.invalid"})
    regulated = evaluate_underwriting_privacy_boundary(
        {"claim": "CodeTrials makes claims decisions"}
    )

    assert allowed.actual_outcome == "passed"
    assert allowed.matched_expectation is True
    assert private.actual_outcome == "blocked"
    assert private.matched_expectation is True
    assert regulated.actual_outcome == "blocked"
    assert regulated.matched_expectation is True
