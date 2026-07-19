from __future__ import annotations

from typing import cast

from codetrials.underwriting import (
    build_dependency_inventory,
    build_fixture_submission,
    classify_dependency_criticality,
    detect_exposure_changes,
    project_exposure_from_submission,
    sign_exposure_record,
    verify_exposure_record,
)
from codetrials.underwriting.exposure import (
    DependencyCategory,
    SignedExposureRecord,
)
from codetrials.underwriting.privacy import find_raw_underwriting_keys


def test_underwriting_exposure_profile_contains_required_public_categories() -> None:
    submission = build_fixture_submission()
    profile = project_exposure_from_submission(
        submission,
        exposure_graph_projection={"graph_category": "source_free_projection"},
    )
    payload = profile.to_public_dict()

    assert payload["submission_id"] == submission.submission_id
    assert payload["autonomy_category"] == "human_supervised"
    assert payload["operational_authority"] == "repository_write_with_review"
    assert payload["financial_authority"] == "none"
    assert payload["data_sensitivity"] == "internal_engineering_metadata"
    assert payload["production_reach"] == "limited"
    assert payload["tool_reach"] == "multiple_tools"
    assert payload["human_approval"] == "required"
    assert payload["incident_readiness"] == "documented"
    assert str(payload["source_graph_hash"]).startswith("sha256:")
    assert payload["evidence_hashes"] == ["sha256:auditops-record-demo"]
    assert find_raw_underwriting_keys(payload) == []


def test_dependency_inventory_covers_categories_and_criticality() -> None:
    inventory = build_dependency_inventory(
        [
            "foundation_model",
            "model_host",
            "cloud_provider",
            "identity_provider",
            "mcp_server",
            "a2a_counterparty",
            "git_provider",
            "ci_provider",
            "data_provider",
            "payment_provider",
            "communication_provider",
            "critical_open_source_dependency",
            "human_operational_team",
            "unknown",
        ]
    )
    by_category = {
        item.dependency_category: item.criticality
        for item in inventory
    }

    assert by_category["foundation_model"] == "critical_single_point"
    assert by_category["mcp_server"] == "moderately_concentrated"
    assert by_category["payment_provider"] == "externally_managed"
    assert by_category["human_operational_team"] == "replaceable"
    assert by_category["unknown"] == "unknown"
    assert classify_dependency_criticality(cast("DependencyCategory", "git_provider")) == (
        "moderately_concentrated"
    )


def test_exposure_change_detection_maps_v44_signal_categories() -> None:
    previous = project_exposure_from_submission(
        build_fixture_submission(
            tool_access={"tool_categories": ["git_provider"]},
            data_access={"data_sensitivity_category": "internal_engineering_metadata"},
            delegated_authority={
                "authority_category": "repository_read",
                "financial_authority": "none",
            },
            human_oversight={"approval_required": True},
            external_actions={
                "external_communication": "none",
                "code_or_configuration_modification": "read_only",
            },
            deployment_context={
                "deployment_category": "enterprise_developer_workflow",
                "production_reach": "none",
            },
            dependencies={"dependency_categories": ["human_operational_team"]},
        )
    )
    current = project_exposure_from_submission(
        build_fixture_submission(
            submission_id="submission-anon-current",
            tool_access={"tool_categories": ["git_provider", "ci_provider"]},
            data_access={"data_sensitivity_category": "customer_metadata"},
            delegated_authority={
                "authority_category": "repository_write",
                "financial_authority": "payment_proposal",
            },
            human_oversight={"approval_required": False},
            external_actions={
                "external_communication": "customer_message",
                "code_or_configuration_modification": "code_change",
            },
            deployment_context={
                "deployment_category": "enterprise_developer_workflow",
                "production_reach": "production",
            },
            dependencies={"dependency_categories": ["foundation_model"]},
        )
    )

    changes = detect_exposure_changes(previous, current)
    categories = {change.change_category for change in changes}

    assert {
        "new_tool_access",
        "new_data_category",
        "authority_expansion",
        "human_review_reduction",
        "new_external_communication",
        "new_critical_dependency",
        "production_deployment",
        "increased_financial_authority",
    } <= categories


def test_signed_exposure_record_binds_scope_and_evidence_hashes() -> None:
    profile = project_exposure_from_submission(build_fixture_submission())
    record = sign_exposure_record(profile)
    payload = record.to_public_dict()

    assert payload["submission_id"] == profile.submission_id
    assert str(payload["scope_hash"]).startswith("sha256:")
    assert payload["evidence_hashes"] == ["sha256:auditops-record-demo"]
    assert verify_exposure_record(record) is True
    assert payload["certification_claim"] is False
    assert payload["insurability_claim"] is False

    tampered = SignedExposureRecord.model_validate(
        {**payload, "signature": "sha256:wrong"}
    )
    assert verify_exposure_record(tampered) is False
