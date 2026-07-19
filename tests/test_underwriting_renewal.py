from __future__ import annotations

from codetrials.underwriting import (
    assert_underwriting_public_artifact,
    build_claims_evidence_package,
    build_claims_evidence_timeline,
    build_factual_causation_support,
    build_fixture_appetite_profile,
    build_fixture_submission,
    build_signed_incident_history_profile,
    build_underwriting_evidence_graph,
    build_underwriting_evidence_package,
    compare_renewal_states,
    compile_appetite_profile,
    define_default_risk_control_conditions,
    evaluate_appetite,
    evaluate_covenants,
    generate_renewal_evidence_requests,
    normalize_covenant_signal,
    project_exposure_from_submission,
    sign_underwriting_evidence_record,
    verify_claims_evidence_package,
)


def test_renewal_comparison_prioritizes_material_and_stale_changes() -> None:
    previous = build_fixture_submission()
    current = build_fixture_submission(
        submission_id="submission-renewal-current",
        delegated_authority={
            "authority_category": "production_write_with_review",
            "authority_envelope_hash": "sha256:authority-renewal",
        },
        dependencies={"dependency_categories": ["foundation_model", "mcp_server"]},
        testing_records=[
            {
                "record_category": "auditops_technical_testing_record",
                "record_hash": "sha256:auditops-stale",
                "evidence_status": "stale",
            }
        ],
    )
    comparison = compare_renewal_states(previous=previous, current=current)

    categories = {change["change_category"] for change in comparison.changes}
    assert {"authority", "testing", "dependencies"} <= categories
    assert comparison.material_change_count >= 3
    assert comparison.stale_evidence_count == 1
    requests = generate_renewal_evidence_requests(comparison)
    assert requests[0].priority in {"high", "critical"}
    assert {request.request_kind for request in requests} >= {
        "updated_authority",
        "updated_testing",
        "dependency_information",
    }
    assert_underwriting_public_artifact(comparison.to_public_dict(), source="renewal-test")


def test_claims_evidence_timeline_uses_allowed_event_sources() -> None:
    timeline = build_claims_evidence_timeline(
        [
            {
                "event_kind": "decision_receipt",
                "time_bucket": "day_0",
                "source_hash": "sha256:decision",
                "summary_category": "external_review_recorded",
            },
            {
                "event_kind": "permit",
                "time_bucket": "day_0",
                "artifact_hashes": ["sha256:permit"],
                "summary_category": "authority_allowed",
            },
            {
                "event_kind": "signal",
                "time_bucket": "day_1",
                "source_hash": "sha256:signal",
                "summary_category": "runtime_warning",
            },
            {
                "event_kind": "incident",
                "time_bucket": "day_1",
                "source_hash": "sha256:incident",
                "summary_category": "incident_detected",
            },
            {
                "event_kind": "testing_record",
                "time_bucket": "day_2",
                "source_hash": "sha256:test",
                "summary_category": "verification_completed",
            },
            {
                "event_kind": "remediation",
                "time_bucket": "day_3",
                "source_hash": "sha256:remediation",
                "summary_category": "control_restored",
            },
        ]
    )

    assert [event["sequence"] for event in timeline.events] == [1, 2, 3, 4, 5, 6]
    assert {event["event_kind"] for event in timeline.events} == {
        "decision_receipt",
        "permit",
        "signal",
        "incident",
        "testing_record",
        "remediation",
    }
    assert timeline.signature.startswith("sha256:")
    assert_underwriting_public_artifact(timeline.to_public_dict(), source="timeline-test")


def test_factual_causation_support_has_no_legal_or_policy_conclusion() -> None:
    support = build_factual_causation_support(
        action_occurred="tool_invocation_bucket",
        identity_involved="identity_hash_bucket",
        authority_existed="repository_write_with_review",
        controls_existed=["human_approval", "tool_authorization"],
        decisions_recorded=["external_review_recorded"],
        evidence_changed=["testing_record_updated"],
        recovery_occurred=["rollback_completed"],
        unknown_facts=["provider_internal_state"],
    )

    assert support.legal_causation_conclusion is False
    assert support.policy_causation_conclusion is False
    assert support.unknown_facts == ["provider_internal_state"]
    assert_underwriting_public_artifact(support.to_public_dict(), source="support-test")


def test_claims_evidence_package_binds_timeline_artifacts_and_chain_of_custody() -> None:
    submission = build_fixture_submission()
    exposure = project_exposure_from_submission(submission)
    incident_profile = build_signed_incident_history_profile(
        submission_id=submission.submission_id,
        incidents=[],
        near_misses=[],
    )
    graph = build_underwriting_evidence_graph(
        submission=submission,
        exposure_profile=exposure,
        incident_profile=incident_profile,
        evidence_records=[
            {"evidence_kind": "auditops_technical_testing_record", "source_hash": "sha256:test"},
            {"evidence_kind": "agent_passport", "source_hash": "sha256:passport"},
            {"evidence_kind": "identity_record", "source_hash": "sha256:identity"},
            {"evidence_kind": "privacy_result", "source_hash": "sha256:privacy"},
            {"evidence_kind": "conformance_result", "source_hash": "sha256:conformance"},
        ],
    )
    evidence_package = build_underwriting_evidence_package(
        submission=submission,
        exposure_profile=exposure,
        incident_profile=incident_profile,
        graph=graph,
    )
    appetite = compile_appetite_profile(build_fixture_appetite_profile())
    evaluation = evaluate_appetite(
        compiled_profile=appetite,
        submission=submission,
        evidence_package=evidence_package,
    )
    evidence_record = sign_underwriting_evidence_record(
        submission=submission,
        compiled_profile=appetite,
        evidence_package=evidence_package,
        evaluation=evaluation,
    )
    timeline = build_claims_evidence_timeline(
        [{"event_kind": "signal", "source_hash": "sha256:signal"}]
    )
    support = build_factual_causation_support(
        action_occurred="source_free_action",
        identity_involved="identity_hash_bucket",
        authority_existed="repository_write_with_review",
        controls_existed=["human_approval"],
        decisions_recorded=[],
        evidence_changed=["signal_changed"],
        recovery_occurred=[],
        unknown_facts=["external_provider_state"],
    )
    condition_state = evaluate_covenants(
        conditions=define_default_risk_control_conditions()[:1],
        signals=[
            normalize_covenant_signal(
                {
                    "signal_type": "objective_state",
                    "signal_status": "ok",
                    "source_hash": "sha256:covenant-signal",
                    "affected_condition_categories": ["maintain_human_approval"],
                }
            )
        ],
    )

    package = build_claims_evidence_package(
        timeline=timeline,
        factual_support=support,
        evidence_record=evidence_record,
        condition_state=condition_state.overall_status,
        incident_state="no_observed_incident",
        verification_results=["timeline_signature_verified"],
    )

    assert package.chain_of_custody_hash.startswith("sha256:")
    assert package.legal_causation_conclusion is False
    assert package.policy_causation_conclusion is False
    assert verify_claims_evidence_package(package)
    assert not verify_claims_evidence_package(package.model_copy(update={"signature": "sha256:x"}))
    assert_underwriting_public_artifact(package.to_public_dict(), source="claims-package-test")
