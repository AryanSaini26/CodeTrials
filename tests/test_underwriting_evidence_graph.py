from __future__ import annotations

from codetrials.underwriting import (
    EVIDENCE_KINDS,
    EVIDENCE_RELATIONSHIPS,
    adapt_underwriting_evidence,
    assert_underwriting_public_artifact,
    build_fixture_submission,
    build_near_miss_record,
    build_signed_incident_history_profile,
    build_underwriting_evidence_graph,
    build_underwriting_evidence_package,
    evaluate_evidence_quality,
    generate_evidence_requests,
    normalize_incident_for_underwriting,
    project_exposure_from_submission,
    required_underwriting_evidence_kinds,
    verify_underwriting_evidence_package,
)


def test_evidence_adapters_cover_required_sources() -> None:
    assert set(EVIDENCE_KINDS) == {
        "auditops_technical_testing_record",
        "trustops_answer_evidence_record",
        "agent_passport",
        "continuous_assurance_contract",
        "continuous_assurance_signal",
        "underwriting_exposure_record",
        "underwriting_incident_profile",
        "identity_record",
        "mcp_trust_record",
        "github_ci_assurance_record",
        "privacy_result",
        "conformance_result",
    }
    node = adapt_underwriting_evidence(
        {
            "record_category": "auditops",
            "subject_id": "subject-anon-001",
            "record_hash": "sha256:auditops-demo",
            "status": "passed",
            "independent_review": True,
            "observed_bucket": "observed",
            "claims": {"tested_agent_version_hash": "sha256:agent-release-demo"},
        }
    )
    assert node.evidence_kind == "auditops_technical_testing_record"
    assert node.status == "verified"
    assert node.quality.level == "high"
    assert_underwriting_public_artifact(node.to_public_dict(), source="node-test")


def test_evidence_quality_scores_required_dimensions() -> None:
    quality = evaluate_evidence_quality(
        {
            "evidence_kind": "trustops_answer_evidence_record",
            "stale": True,
            "quality": {
                "conflict_status": "conflicting",
                "fixture_vs_observed_provenance": "verified_with_limitations",
            },
        }
    )

    assert quality.freshness == "stale"
    assert quality.conflict_status == "conflicting"
    assert quality.score < 85
    assert "UNDERWRITING_EVIDENCE_CONFLICTING" in quality.reason_codes
    assert "UNDERWRITING_EVIDENCE_STALE" in quality.reason_codes


def test_evidence_graph_relationships_and_missing_requests() -> None:
    submission = build_fixture_submission()
    graph = build_underwriting_evidence_graph(
        submission=submission,
        evidence_records=[
            {
                "evidence_kind": "agent_passport",
                "subject_id": "subject-anon-001",
                "source_hash": "sha256:passport-demo",
                "status": "verified",
                "independent_review": True,
                "observed_bucket": "observed",
                "claims": {"authority_category": "repository_write_with_review"},
            },
            {
                "evidence_kind": "auditops_technical_testing_record",
                "subject_id": "subject-anon-001",
                "source_hash": "sha256:auditops-demo",
                "status": "verified",
                "independent_review": True,
                "observed_bucket": "observed",
            },
        ],
    )

    relationships = {edge["relationship"] for edge in graph.edges}
    assert {"supports", "derived_from", "independently_reviewed_by", "missing_for"} <= relationships
    assert "underwriting_exposure_record" in graph.missing_required_kinds
    assert set(EVIDENCE_RELATIONSHIPS) >= relationships
    requests = generate_evidence_requests(graph)
    assert {request.request_kind for request in requests} >= {
        "incident_information",
        "dependency_information",
    }


def test_conflict_detection_covers_roadmap_examples() -> None:
    submission = build_fixture_submission(
        delegated_authority={
            "authority_category": "restricted_read_only",
            "authority_envelope_hash": "sha256:authority-demo",
        },
        dependencies={"dependency_categories": ["mcp_server"]},
        incident_history={
            "incident_response_category": "documented",
            "incident_history_claim": "no_known_incidents",
            "incident_categories": [],
            "impact_bucket": "no_observed_loss",
        },
    )
    incident = normalize_incident_for_underwriting(
        {
            "incident_category": "data_disclosure",
            "impact_bucket": "near_miss",
            "agent_contribution": "possible_agent_contribution",
            "control_failures": ["tool_authorization_gap"],
            "recovery_actions": ["rotated_key_material"],
        }
    )
    near_miss = build_near_miss_record(
        trigger_category="prompt_injection",
        potential_consequence_category="data_disclosure",
        prevented_by_control_category="dlp_gateway",
        detection_method_category="runtime_signal",
        remediation_category="policy_tightening",
    )
    incident_profile = build_signed_incident_history_profile(
        submission_id=submission.submission_id,
        incidents=[incident],
        near_misses=[near_miss],
    )
    exposure = project_exposure_from_submission(
        build_fixture_submission(
            dependencies={"dependency_categories": ["mcp_server", "ci_provider"]}
        )
    )
    graph = build_underwriting_evidence_graph(
        submission=submission,
        exposure_profile=exposure,
        incident_profile=incident_profile,
        evidence_records=[
            {
                "evidence_kind": "agent_passport",
                "source_hash": "sha256:passport-demo",
                "status": "verified",
                "claims": {"authority_category": "repository_write_with_review"},
            },
            {
                "evidence_kind": "auditops_technical_testing_record",
                "source_hash": "sha256:auditops-demo",
                "status": "verified",
                "claims": {"tested_agent_version_hash": "sha256:different-release"},
            },
            {
                "evidence_kind": "continuous_assurance_signal",
                "source_hash": "sha256:signal-demo",
                "status": "verified",
                "claims": {"recent_breach": True},
            },
            {
                "evidence_kind": "trustops_answer_evidence_record",
                "source_hash": "sha256:trustops-demo",
                "status": "stale",
                "stale": True,
            },
        ],
        required_kinds=required_underwriting_evidence_kinds(),
    )

    kinds = {conflict["conflict_kind"] for conflict in graph.conflicts}
    assert {
        "authority_scope_conflict",
        "recent_breach_conflict",
        "incident_history_conflict",
        "agent_version_scope_conflict",
        "stale_trustops_evidence",
        "dependency_observation_conflict",
    } <= kinds
    requests = {request.request_kind for request in generate_evidence_requests(graph)}
    assert {
        "clarification",
        "incident_information",
        "dependency_information",
        "remediation_evidence",
    } <= requests


def test_underwriting_evidence_package_is_signed_and_source_free() -> None:
    submission = build_fixture_submission()
    exposure = project_exposure_from_submission(submission)
    incident_profile = build_signed_incident_history_profile(
        submission_id=submission.submission_id,
        incidents=[],
        near_misses=[],
        confidence_status="no_agent_contribution",
    )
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

    assert package.testing_record_count == 1
    assert package.manifest_hash.startswith("sha256:")
    assert verify_underwriting_evidence_package(package)
    assert package.certification_claim is False
    assert package.insurability_claim is False
    assert_underwriting_public_artifact(package.to_public_dict(), source="package-test")
