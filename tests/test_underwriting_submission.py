from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
import yaml

from codetrials.underwriting import (
    REQUIRED_SUBMISSION_SECTIONS,
    SUPPORTED_DEPLOYMENT_CATEGORIES,
    AgentRiskSubmission,
    build_fixture_submission,
    build_submission_from_auditops_import,
    build_submission_from_trustops_import,
    check_submission_completeness,
    compare_submissions,
    load_submission,
    parse_submission,
    sign_submission_attestation,
    verify_submission_attestation,
)
from codetrials.underwriting.privacy import find_raw_underwriting_keys


def test_agent_risk_submission_v1_has_required_sections_and_bindings() -> None:
    submission = build_fixture_submission()
    payload = submission.to_public_dict()

    assert set(REQUIRED_SUBMISSION_SECTIONS) <= payload.keys()
    assert "enterprise_developer_workflow" in SUPPORTED_DEPLOYMENT_CATEGORIES
    bindings = cast("dict[str, object]", payload["bindings"])
    assert bindings["passport_hash"] == "sha256:passport-demo"
    assert bindings["agent_card_hash"] == "sha256:agent-card-demo"
    assert bindings["vendor_issuer_hash"] == "sha256:issuer-demo"
    assert bindings["agent_release_hash"] == "sha256:agent-release-demo"
    assert bindings["authority_envelope_hash"] == "sha256:authority-demo"
    assert bindings["auditops_scope_record_hash"] == "sha256:auditops-scope-demo"
    assert find_raw_underwriting_keys(payload) == []


def test_submission_intake_supports_json_yaml_csv_and_api(tmp_path: Path) -> None:
    submission = build_fixture_submission()
    payload = submission.to_public_dict()

    json_result = parse_submission(json.dumps(payload), input_format="json")
    yaml_result = parse_submission(yaml.safe_dump(payload), input_format="yaml")
    api_result = parse_submission(json.dumps(payload), input_format="api")

    csv_text = "section,key,value\nsubject_agent,agent_category,coding_agent\n"
    csv_result = parse_submission(csv_text, input_format="csv")

    assert json_result.submission is not None
    assert yaml_result.submission is not None
    assert api_result.submission is not None
    assert csv_result.submission is not None
    assert csv_result.input_format == "csv"

    path = tmp_path / "submission.yaml"
    path.write_text(yaml.safe_dump(payload), encoding="utf-8")
    loaded = load_submission(path)
    assert loaded.input_format == "yaml"


def test_xlsx_template_intake_is_explicit_source_free_placeholder(tmp_path: Path) -> None:
    xlsx = tmp_path / "submission.xlsx"
    xlsx.write_bytes(b"fixture-xlsx-template")

    result = load_submission(xlsx)

    assert result.input_format == "xlsx"
    assert result.unsupported_format is True
    assert result.submission is None
    assert result.reason_codes == ["UNDERWRITING_TECHNICAL_FACTS_ONLY"]


def test_submission_imports_from_trustops_and_auditops_records() -> None:
    trustops = build_submission_from_trustops_import(
        {"record_hash": "sha256:trustops-record-demo"}
    )
    auditops = build_submission_from_auditops_import(
        {"record_hash": "sha256:auditops-record-demo-2"}
    )

    assert trustops.submission_id == "submission-trustops-import"
    assert trustops.testing_records[0]["record_category"] == "trustops_answer_evidence_record"
    assert auditops.submission_id == "submission-auditops-import"
    assert auditops.testing_records[0]["record_category"] == "auditops_technical_testing_record"


def test_submission_completeness_detects_missing_required_categories() -> None:
    submission = build_fixture_submission(
        delegated_authority={},
        data_access={},
        tool_access={},
        dependencies={},
        human_oversight={},
        incident_history={},
        testing_records=[],
    )

    result = check_submission_completeness(submission)

    assert result.complete is False
    assert {
        "authority",
        "data_classification",
        "tool_inventory",
        "dependency_information",
        "human_oversight",
        "incident_response",
        "testing_evidence",
    } <= set(result.missing_categories)
    assert "UNDERWRITING_DEPENDENCY_UNKNOWN" in result.reason_codes
    assert "UNDERWRITING_TEST_RECORD_INVALID" in result.reason_codes


def test_submission_completeness_flags_unsupported_deployment() -> None:
    submission = build_fixture_submission(
        deployment_context={"deployment_category": "unsupported_space_agent"}
    )

    result = check_submission_completeness(submission)

    assert result.complete is False
    assert result.unsupported_categories == ["unsupported_deployment"]
    assert "UNDERWRITING_SCOPE_MISMATCH" in result.reason_codes


def test_submission_comparison_groups_scope_authority_dependency_evidence_and_incident_changes(
) -> None:
    initial = build_fixture_submission()
    current = build_fixture_submission(
        submission_id="submission-anon-002",
        deployment_context={"deployment_category": "customer_support_workflow"},
        delegated_authority={"authority_category": "external_action_with_review"},
        dependencies={"dependency_categories": ["model_provider", "payment_provider"]},
        testing_records=[
            {
                "record_category": "auditops_technical_testing_record",
                "record_hash": "sha256:new-record",
                "evidence_status": "stale",
            }
        ],
        incident_history={
            "incident_response_category": "documented",
            "incident_categories": ["data_disclosure"],
            "impact_bucket": "near_miss",
        },
    )

    comparison = compare_submissions(initial, current)

    assert "deployment_context" in comparison.scope_changes
    assert "delegated_authority" in comparison.authority_changes
    assert "dependencies" in comparison.dependency_changes
    assert "testing_records" in comparison.evidence_changes
    assert "incident_history" in comparison.incident_changes
    assert "UNDERWRITING_SCOPE_MISMATCH" in comparison.reason_codes


def test_submission_attestation_signs_origin_and_integrity_only() -> None:
    submission = build_fixture_submission()
    signed = sign_submission_attestation(submission, origin_category="fixture")

    assert verify_submission_attestation(signed) is True
    assert signed.attestation.signature is not None
    assert signed.attestation.certification_claim is False
    assert signed.attestation.insurability_claim is False

    tampered = AgentRiskSubmission.model_validate(
        {
            **signed.to_public_dict(),
            "attestation": {
                **signed.attestation.model_dump(mode="json"),
                "signature": "sha256:wrong",
            },
        }
    )
    assert verify_submission_attestation(tampered) is False


def test_submission_rejects_private_or_regulated_public_payload() -> None:
    payload = build_fixture_submission().to_public_dict()
    payload["subject_agent"] = {"email": "private@example.invalid"}

    with pytest.raises(ValueError):
        AgentRiskSubmission.model_validate(payload).to_public_dict()
