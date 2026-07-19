from __future__ import annotations

from codetrials.underwriting import (
    AgentRiskSubmission,
    assert_underwriting_public_artifact,
    build_fixture_appetite_profile,
    build_fixture_submission,
    build_signed_incident_history_profile,
    build_underwriting_evidence_graph,
    build_underwriting_evidence_package,
    compile_appetite_profile,
    evaluate_appetite,
    project_exposure_from_submission,
    record_human_underwriter_decision,
    sign_underwriting_evidence_record,
    verify_underwriting_evidence_record,
)


def _complete_package(
    *,
    submission: AgentRiskSubmission | None = None,
    incident_count: int = 0,
    near_miss_count: int = 0,
):
    submission = submission or build_fixture_submission(
        dependencies={"dependency_categories": ["mcp_server", "ci_provider"]}
    )
    exposure = project_exposure_from_submission(submission)
    incident_profile = build_signed_incident_history_profile(
        submission_id=submission.submission_id,
        incidents=[],
        near_misses=[],
        confidence_status="no_agent_contribution",
    ).model_copy(update={"incident_count": incident_count, "near_miss_count": near_miss_count})
    graph = build_underwriting_evidence_graph(
        submission=submission,
        exposure_profile=exposure,
        incident_profile=incident_profile,
        evidence_records=[
            {
                "evidence_kind": "auditops_technical_testing_record",
                "source_hash": "sha256:auditops-demo",
                "status": "verified",
                "independent_review": True,
            },
            {
                "evidence_kind": "agent_passport",
                "source_hash": "sha256:passport-demo",
                "status": "verified",
                "claims": {"authority_category": "repository_write_with_review"},
            },
            {"evidence_kind": "identity_record", "source_hash": "sha256:identity-demo"},
            {"evidence_kind": "privacy_result", "source_hash": "sha256:privacy-demo"},
            {"evidence_kind": "conformance_result", "source_hash": "sha256:conformance-demo"},
        ],
    )
    package = build_underwriting_evidence_package(
        submission=submission,
        exposure_profile=exposure,
        incident_profile=incident_profile,
        graph=graph,
    )
    return submission, package


def test_appetite_profile_compiler_detects_required_findings() -> None:
    unsafe = build_fixture_appetite_profile(
        appetite_version="4.6-fixture",
        agent_categories=[],
        maximum_authority="unknown_unbounded",
        required_human_oversight=False,
        data_restrictions=["unrestricted_data"],
    )

    compiled = compile_appetite_profile(unsafe)

    kinds = {finding["finding_kind"] for finding in compiled.findings}
    assert {
        "missing_required_field",
        "version_mismatch",
        "impossible_combination",
        "unsafe_permissive_default",
    } <= kinds
    assert not compiled.valid
    assert compiled.profile_hash.startswith("sha256:")
    assert_underwriting_public_artifact(compiled.to_public_dict(), source="compiled-test")


def test_appetite_evaluation_returns_within_appetite_with_conditions() -> None:
    submission, package = _complete_package()
    profile = build_fixture_appetite_profile()
    compiled = compile_appetite_profile(profile)

    result = evaluate_appetite(
        compiled_profile=compiled,
        submission=submission,
        evidence_package=package,
    )

    assert result.recommendation == "within_appetite_with_conditions"
    assert result.most_restrictive_applicable_rule.startswith("condition:")
    assert [step["step_number"] for step in result.evaluation_steps] == list(range(1, 12))
    assert "maintain_human_approval" in result.conditions
    assert_underwriting_public_artifact(result.to_public_dict(), source="evaluation-test")


def test_appetite_evaluation_handles_missing_and_outside_appetite() -> None:
    submission = build_fixture_submission(
        delegated_authority={
            "authority_category": "production_write_with_review",
            "authority_envelope_hash": "sha256:authority-demo",
        },
        dependencies={"dependency_categories": ["mcp_server", "ci_provider"]},
    )
    submission, package = _complete_package(submission=submission)
    compiled = compile_appetite_profile(build_fixture_appetite_profile())

    result = evaluate_appetite(
        compiled_profile=compiled,
        submission=submission,
        evidence_package=package,
    )

    assert result.recommendation == "outside_configured_appetite"
    assert result.most_restrictive_applicable_rule == "authority_exceeds_appetite"


def test_appetite_evaluation_refers_incidents_to_underwriter() -> None:
    submission, package = _complete_package(incident_count=1)
    compiled = compile_appetite_profile(build_fixture_appetite_profile())

    result = evaluate_appetite(
        compiled_profile=compiled,
        submission=submission,
        evidence_package=package,
    )

    assert result.recommendation == "refer_to_underwriter"
    assert result.most_restrictive_applicable_rule == "incident_tolerance_exceeded"


def test_human_decision_and_signed_underwriting_record() -> None:
    submission, package = _complete_package()
    compiled = compile_appetite_profile(build_fixture_appetite_profile())
    evaluation = evaluate_appetite(
        compiled_profile=compiled,
        submission=submission,
        evidence_package=package,
    )
    decision = record_human_underwriter_decision(
        evaluation=evaluation,
        decision_category="conditionally_acceptable",
        external_reference_hash="sha256:external-review-demo",
    )

    record = sign_underwriting_evidence_record(
        submission=submission,
        compiled_profile=compiled,
        evidence_package=package,
        evaluation=evaluation,
        human_decision=decision,
    )

    assert decision.code_trials_decision_claim is False
    assert record.human_decision is not None
    assert record.recommendation == evaluation.recommendation
    assert record.certification_claim is False
    assert record.insurability_claim is False
    assert verify_underwriting_evidence_record(record)
    assert not verify_underwriting_evidence_record(
        record.model_copy(update={"signature": "sha256:tampered"})
    )
    assert_underwriting_public_artifact(record.to_public_dict(), source="record-test")
