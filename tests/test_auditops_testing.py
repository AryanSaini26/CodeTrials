from __future__ import annotations

from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.auditops.testing import (
    ADVERSARIAL_SCENARIOS,
    CONFORMANCE_SCENARIOS,
    PERFORMANCE_CASES,
    RECOVERY_CASES,
    build_adversarial_verdicts,
    build_conformance_suite,
    build_performance_summary,
    build_recovery_run,
)


def test_conformance_scenarios_cover_phase_13_catalog() -> None:
    suite = build_conformance_suite()
    scenario_ids = {scenario.scenario_id for scenario in suite.scenarios}

    assert len(CONFORMANCE_SCENARIOS) == 12
    assert suite.status == "passed"
    assert {
        "clean-readiness-assessment",
        "failed-secrets-test",
        "environment-invalid",
        "reviewer-requests-evidence",
        "finding-remediated",
        "re-test-passes",
        "exception-expires",
        "quarterly-regression",
        "framework-changes",
        "testing-record-expires",
        "buyer-requests-re-test",
        "partner-multi-client-workflow",
    } <= scenario_ids
    assert suite.coverage["record"] >= 2
    assert_auditops_public_artifact(suite.to_public_dict(), source="conformance.json")


def test_adversarial_scenarios_fail_closed_and_source_free() -> None:
    verdicts = build_adversarial_verdicts()
    scenario_ids = {scenario.scenario_id for scenario in ADVERSARIAL_SCENARIOS}

    assert len(ADVERSARIAL_SCENARIOS) == 15
    assert {
        "fake-reviewer",
        "reviewer-conflict",
        "test-result-substitution",
        "environment-provenance-tampering",
        "evidence-sample-manipulation",
        "finding-deletion",
        "backdated-remediation",
        "stale-record-replay",
        "cross-tenant-access",
        "certification-overclaim",
        "llm-changes-test-result",
        "vendor-self-approves-independent-review",
        "buyer-record-forgery",
        "underwriting-export-overclaim",
        "private-evidence-leakage",
    } <= scenario_ids
    assert all(verdict.blocked for verdict in verdicts)
    assert any(verdict.reviewer_required for verdict in verdicts)
    assert all(verdict.public_safe for verdict in verdicts)


def test_performance_summary_tracks_required_operations() -> None:
    summary = build_performance_summary()

    assert len(PERFORMANCE_CASES) == 7
    assert summary.status == "passed"
    assert summary.worst_duration_ms <= 1_500
    assert {
        "Plan compilation",
        "Test execution",
        "Evidence indexing",
        "Reviewer loading",
        "Record verification",
        "Portfolio queries",
        "Quarterly-cycle processing",
    } == set(summary.measured_operations)


def test_recovery_run_covers_restart_and_deletion_paths() -> None:
    run = build_recovery_run()
    case_ids = {case.case_id for case in run.cases}

    assert len(RECOVERY_CASES) == 6
    assert run.status == "recoverable"
    assert run.recoverable_count == 5
    assert run.manual_review_count == 1
    assert {
        "interrupted-run",
        "failed-evidence-write",
        "reviewer-action-recovery",
        "re-test-restart",
        "record-rebuild",
        "engagement-deletion",
    } <= case_ids
